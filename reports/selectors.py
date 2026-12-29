from django.db.models import Q

from .models import Report


def public():
    return Report.objects.filter(hidden=False, state="open")


def filtered(params):
    items = public().prefetch_related("photos")
    q = params.get("q", "").strip()[:90]
    if q:
        items = items.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(colour__icontains=q)
            | Q(category__icontains=q)
            | Q(town__icontains=q)
        )
    for field in ["town", "category", "kind"]:
        if value := params.get(field):
            items = items.filter(**{field: value[:45]})
    order = {"oldest": "created", "date": "-date"}.get(params.get("sort"), "-created")
    return items.order_by(order, "pk")
