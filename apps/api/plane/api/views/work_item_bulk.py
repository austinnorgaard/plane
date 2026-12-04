# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

"""REST v1 bulk update (PLN-129) and bulk create (PLN-131) of work items.

``POST /api/v1/workspaces/<slug>/projects/<project_id>/work-items/bulk-update/``

Body: ``{"work_item_ids": [...], "state": <id>, "priority": <str>, "labels": [...], "assignees": [...],
"cycle": <id or null>}``, at least one change. ``labels`` and ``assignees`` are added to the existing ones. At most
500 work items per call. One transaction (all or nothing), per-item activity, one live event for the whole batch.
Answer 200 ``{"updated": [ids], "unchanged": [ids]}``; invalid input is 400 and nothing changes.

``POST /api/v1/workspaces/<slug>/projects/<project_id>/work-items/bulk-create/``

Body: ``{"work_items": [...]}``, up to 100 items, each shaped like the single create body (see BULK_CREATE_FIELDS).
Every item is validated first; any invalid item is a 400 listing the errors by index, and nothing is created.
Items whose (external_source, external_id) already exist in the project are not created and are reported as
conflicts; a pair repeated inside the request is a 400. The others are created in one transaction. Activity and
webhooks per item after the commit, and ONE live event for the batch. 201 when every item was created, 200 when at
least one was a conflict; ``results`` lists every item in request order with its id, sequence_id and key.
"""

# Python imports
import json

# Django imports
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction
from django.utils import timezone

# Third party imports
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, OpenApiTypes
from rest_framework import status
from rest_framework.response import Response

# Module imports
from plane.api.serializers import IssueSerializer
from plane.api.views.page import _request_body_size
from plane.app.permissions import ProjectEntityPermission
from plane.bgtasks.issue_activities_task import issue_activity
from plane.bgtasks.webhook_task import model_activity
from plane.db.models import Issue, Project
from plane.utils.host import base_host
from plane.utils.live_events import publish_work_item_event
from plane.utils.openapi import work_item_docs
from plane.utils.uuid import convert_uuid_to_integer
from plane.utils.work_item_bulk_update import SUPPORTED_CHANGES, BulkUpdateError, bulk_update_work_items

from .base import BaseAPIView

BULK_CREATE_MAX = 100
# The writable fields of the single create that a bulk item may carry. created_by and created_at are not taken:
# every item is created by the caller, now.
BULK_CREATE_FIELDS = {
    "name",
    "description_html",
    "state",
    "priority",
    "labels",
    "assignees",
    "parent",
    "start_date",
    "target_date",
    "estimate_point",
    "type_id",
    "external_id",
    "external_source",
}


class WorkItemBulkUpdateAPIEndpoint(BaseAPIView):
    permission_classes = [ProjectEntityPermission]

    @work_item_docs(
        operation_id="bulk_update_work_items",
        summary="Bulk update work items",
        description=(
            "Update up to 500 work items of a project at once: state, priority, cycle (null removes), and labels or "
            "assignees to add. Runs in one transaction; activity is recorded per work item and one live event is "
            "published for the batch."
        ),
        request=OpenApiTypes.OBJECT,
        examples=[
            OpenApiExample(
                "Move to a state",
                value={
                    "work_item_ids": ["5f1c...", "9a2b..."],
                    "state": "1d7e...",
                },
                request_only=True,
            )
        ],
        responses={
            200: OpenApiResponse(description="Work items updated"),
            400: OpenApiResponse(description="Invalid input; nothing was changed"),
        },
    )
    def post(self, request, slug, project_id):
        if not isinstance(request.data, dict):
            return Response({"non_field_errors": ["Expected an object."]}, status=status.HTTP_400_BAD_REQUEST)
        unknown = sorted(set(request.data) - set(SUPPORTED_CHANGES) - {"work_item_ids"})
        if unknown:
            return Response({"non_field_errors": [f"Unknown fields: {unknown}"]}, status=status.HTTP_400_BAD_REQUEST)
        project = Project.objects.get(pk=project_id, workspace__slug=slug)
        changes = {key: request.data[key] for key in SUPPORTED_CHANGES if key in request.data}
        try:
            result = bulk_update_work_items(
                project,
                request.data.get("work_item_ids"),
                changes,
                actor_id=request.user.id,
                origin=base_host(request=request, is_app=True),
            )
        except BulkUpdateError as e:
            return Response(e.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)


def _item_errors(item):
    """Errors of one bulk create item that the serializer does not catch (it drops unknown keys silently)."""
    if not isinstance(item, dict):
        return {"error": "Each work item must be an object"}
    errors = {}
    unknown = sorted(set(item) - BULK_CREATE_FIELDS)
    if unknown:
        errors["non_field_errors"] = [f"Unknown fields: {unknown} (allowed: {sorted(BULK_CREATE_FIELDS)})"]
    if bool(item.get("external_id")) != bool(item.get("external_source")):
        errors["external_id"] = ["external_id and external_source go together (the pair is what dedupes)"]
    return errors


class WorkItemBulkCreateAPIEndpoint(BaseAPIView):
    permission_classes = [ProjectEntityPermission]

    @work_item_docs(
        operation_id="bulk_create_work_items",
        summary="Bulk create work items",
        description=(
            f'Create up to {BULK_CREATE_MAX} work items in one call. Body: {{"work_items": [...]}}, each item shaped '
            "like the create body (name, description_html, state, priority, labels, assignees, parent, start_date, "
            "target_date, estimate_point, type_id, external_id, external_source); other keys are rejected. If any "
            "item is invalid nothing is created (400, errors by index). Items whose external_source and "
            "external_id already exist in the project are not created and are reported as conflicts; a pair "
            "repeated inside the request is a 400. The others are created in one transaction, with activity per "
            "work item and one live event for the batch. 201 when every item was created, 200 when at least one "
            "was a conflict; results lists every item in request order."
        ),
        request=OpenApiTypes.OBJECT,
        examples=[
            OpenApiExample(
                "Two work items",
                value={
                    "work_items": [
                        {
                            "name": "Grapple cooldown UI",
                            "priority": "high",
                            "external_source": "roadmap",
                            "external_id": "41",
                        },
                        {"name": "Grapple SFX", "state": "1d7e...", "external_source": "roadmap", "external_id": "42"},
                    ]
                },
                request_only=True,
            )
        ],
        responses={
            200: OpenApiResponse(description="Created, with conflicts"),
            201: OpenApiResponse(description="All work items created"),
            400: OpenApiResponse(description="Invalid body or item; nothing was created"),
            413: OpenApiResponse(description="Request body too large"),
        },
    )
    def post(self, request, slug, project_id):
        if _request_body_size(request) > settings.FILE_SIZE_LIMIT:
            return Response({"error": "request body too large"}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        items = request.data.get("work_items") if isinstance(request.data, dict) else None
        if not isinstance(items, list) or not items:
            return Response(
                {"error": 'Body must be {"work_items": [...]} with at least one work item'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(items) > BULK_CREATE_MAX:
            return Response(
                {"error": f"At most {BULK_CREATE_MAX} work items per call", "max_items": BULK_CREATE_MAX},
                status=status.HTTP_400_BAD_REQUEST,
            )
        project = Project.objects.get(pk=project_id, workspace__slug=slug)
        context = {
            "project_id": project_id,
            "workspace_id": project.workspace_id,
            "default_assignee_id": project.default_assignee_id,
        }

        # 1. validate every item; nothing is written when one is wrong
        errors, validated, seen = [], [], {}
        for index, item in enumerate(items):
            item_errors = _item_errors(item)
            if item_errors:
                errors.append({"index": index, "errors": item_errors})
                continue
            # (IssueSerializer.validate already reduces labels and assignees to sets, so repeats cannot reach the
            # unique constraint inside this transaction)
            serializer = IssueSerializer(data=item, context=context)
            if not serializer.is_valid():
                errors.append({"index": index, "errors": serializer.errors})
                continue
            if item.get("external_id"):
                pair = (str(item["external_source"]), str(item["external_id"]))
                if pair in seen:
                    errors.append(
                        {"index": index, "errors": {"error": f"Same external id and source as item {seen[pair]}"}}
                    )
                    continue
                seen[pair] = index
            validated.append((index, item, serializer))
        if errors:
            return Response({"errors": errors}, status=status.HTTP_400_BAD_REQUEST)

        # 2. create in one transaction. The project lock is the one Issue.save takes for the sequence id; taking it
        # first makes the existing-pair check and the creates of concurrent bulk calls run one after the other.
        results, created = [], []
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_xact_lock(%s)", [convert_uuid_to_integer(project.id)])
            existing = {}
            if seen:
                sources, external_ids = {s for s, _ in seen}, {x for _, x in seen}
                for issue_id, source, external_id in Issue.objects.filter(
                    project_id=project_id, external_source__in=sources, external_id__in=external_ids
                ).values_list("id", "external_source", "external_id"):
                    existing[(source, external_id)] = str(issue_id)
            for index, item, serializer in validated:
                pair = (str(item["external_source"]), str(item["external_id"])) if item.get("external_id") else None
                if pair and pair in existing:
                    results.append(
                        {
                            "index": index,
                            "status": "conflict",
                            "error": "Issue with the same external id and external source already exists",
                            "id": existing[pair],
                        }
                    )
                    continue
                # created_by is the caller: DRF copies the API key user onto the Django request, where crum (and so
                # BaseModel.save) reads it; the "created" activity takes its actor from it
                issue = serializer.save()
                created.append((index, item, issue))
                results.append(
                    {
                        "index": index,
                        "status": "created",
                        "id": str(issue.id),
                        "sequence_id": issue.sequence_id,
                        "key": f"{project.identifier}-{issue.sequence_id}",
                    }
                )

            origin = base_host(request=request, is_app=True)
            actor_id = str(request.user.id)
            epoch = int(timezone.now().timestamp())

            def after_commit():
                for _, item, issue in created:
                    issue_activity.delay(
                        type="issue.activity.created",
                        requested_data=json.dumps(item, cls=DjangoJSONEncoder),
                        actor_id=actor_id,
                        issue_id=str(issue.id),
                        project_id=str(project_id),
                        current_instance=None,
                        epoch=epoch,
                        notification=True,
                        origin=origin,
                        live_event=False,  # one live event for the batch, below
                    )
                    model_activity.delay(
                        model_name="issue",
                        model_id=str(issue.id),
                        requested_data=item,
                        current_instance=None,
                        actor_id=actor_id,
                        slug=slug,
                        origin=origin,
                    )
                if created:
                    created_ids = [str(i.id) for _, _, i in created]
                    publish_work_item_event(project_id, created_ids, "issue", "created", actor_id)

            transaction.on_commit(after_commit)

        conflicts = len(results) - len(created)
        return Response(
            {"created": len(created), "conflicts": conflicts, "results": results},
            status=status.HTTP_200_OK if conflicts else status.HTTP_201_CREATED,
        )
