from rest_framework import generics, pagination, permissions, serializers

from .models import Report
from .selectors import filtered


class PublicReport(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = [
            "id",
            "kind",
            "title",
            "colour",
            "category",
            "town",
            "date",
            "description",
            "created",
        ]


class Pages(pagination.PageNumberPagination):
    page_size = 20


class PublicFeed(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = PublicReport
    pagination_class = Pages

    def get_queryset(self):
        return filtered(self.request.query_params).prefetch_related(None)


class PublicDetail(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = PublicReport
    queryset = filtered({}).prefetch_related(None)
