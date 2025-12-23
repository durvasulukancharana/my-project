from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.http import JsonResponse
from django.utils.dateparse import parse_date

from banking.models import Transaction
from banking.api.serializers import TransactionAPISerializer


# ---------------- ALL TRANSACTIONS ----------------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_transactions(request):
    transactions = Transaction.objects.filter(
        user=request.user
    ).order_by("-date")

    serializer = TransactionAPISerializer(transactions, many=True)
    return JsonResponse(serializer.data, safe=False)


# ---------------- FILTER BY DATE ----------------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def filter_transactions(request):
    from_date = request.GET.get("from")
    to_date = request.GET.get("to")

    qs = Transaction.objects.filter(user=request.user)

    if from_date:
        qs = qs.filter(date__date__gte=parse_date(from_date))

    if to_date:
        qs = qs.filter(date__date__lte=parse_date(to_date))

    qs = qs.order_by("-date")

    serializer = TransactionAPISerializer(qs, many=True)
    return JsonResponse(serializer.data, safe=False)


# ---------------- FILTER BY TYPE ----------------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def filter_by_type(request):
    tx_type = request.GET.get("type")  # credit / debit

    if tx_type not in ["credit", "debit"]:
        return JsonResponse({"error": "Invalid transaction type"}, status=400)

    qs = Transaction.objects.filter(
        user=request.user,
        type=tx_type
    ).order_by("-date")

    serializer = TransactionAPISerializer(qs, many=True)
    return JsonResponse(serializer.data, safe=False)


# ---------------- LAST 10 TRANSACTIONS ----------------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def last_ten_transactions(request):
    qs = Transaction.objects.filter(
        user=request.user
    ).order_by("-date")[:10]

    serializer = TransactionAPISerializer(qs, many=True)
    return JsonResponse(serializer.data, safe=False)
