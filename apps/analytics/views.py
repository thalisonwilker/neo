from django.shortcuts import render

from apps.projects.models import ProjectType

from .services import PERIODS, compute, parse_filters


def index(request):
    period, type_id = parse_filters(request)
    return render(request, "analytics/index.html", {
        "m": compute(request.user, period, type_id), "periods": PERIODS, "period": period,
        "types": ProjectType.objects.for_user(request.user), "type_id": type_id,
    })
