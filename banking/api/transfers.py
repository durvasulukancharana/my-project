from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.db import transaction as db_transaction
from django.http import JsonResponse

from banking.models import Account, Transaction, Profile
from banking.api.serializers import (
    MobileTransferSerializer,
    BankTransferSerializer,
    InternalTransferSerializer,
)


# ---------------- SEND TO MOBILE ----------------
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def send_to_mobile(request):
    serializer = MobileTransferSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    amount = serializer.validated_data["amount"]
    mobile = serializer.validated_data["mobile"]

    profile = request.user.profile
    if profile.kyc_status != "approved":
        return JsonResponse({"error": "KYC not approved"}, status=403)

    account = request.user.accounts.first()

    if account.balance < amount:
        return JsonResponse({"error": "Insufficient balance"}, status=400)

    with db_transaction.atomic():
        account.balance -= amount
        account.save()

        Transaction.objects.create(
            user=request.user,
            account=account,
            type="debit",
            amount=amount,
            party=mobile,
            description="Mobile transfer",
        )

    return JsonResponse({"message": "Money sent to mobile successfully"})


# ---------------- SEND TO BANK ACCOUNT ----------------
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def send_to_account(request):
    serializer = BankTransferSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    amount = serializer.validated_data["amount"]
    to_account_number = serializer.validated_data["to_account_number"]
    ifsc = serializer.validated_data["ifsc"]

    profile = request.user.profile
    if profile.kyc_status != "approved":
        return JsonResponse({"error": "KYC not approved"}, status=403)

    try:
        to_account = Account.objects.get(account_number=to_account_number, ifsc_code=ifsc)
    except Account.DoesNotExist:
        return JsonResponse({"error": "Invalid account details"}, status=404)

    from_account = request.user.accounts.first()

    if from_account.balance < amount:
        return JsonResponse({"error": "Insufficient balance"}, status=400)

    with db_transaction.atomic():
        # debit sender
        from_account.balance -= amount
        from_account.save()

        # credit receiver
        to_account.balance += amount
        to_account.save()

        Transaction.objects.create(
            user=request.user,
            account=from_account,
            type="debit",
            amount=amount,
            party=to_account.account_number,
            description="Bank transfer",
        )

        Transaction.objects.create(
            user=to_account.user,
            account=to_account,
            type="credit",
            amount=amount,
            party=from_account.account_number,
            description="Bank transfer received",
        )

    return JsonResponse({"message": "Bank transfer successful"})


# ---------------- INTERNAL ACCOUNT TRANSFER ----------------
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def transfer_between_accounts(request):
    serializer = InternalTransferSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    from_acc_no = serializer.validated_data["from_account"]
    to_acc_no = serializer.validated_data["to_account"]
    amount = serializer.validated_data["amount"]

    try:
        from_account = Account.objects.get(account_number=from_acc_no, user=request.user)
        to_account = Account.objects.get(account_number=to_acc_no, user=request.user)
    except Account.DoesNotExist:
        return JsonResponse({"error": "Invalid account selection"}, status=404)

    if from_account.balance < amount:
        return JsonResponse({"error": "Insufficient balance"}, status=400)

    with db_transaction.atomic():
        from_account.balance -= amount
        to_account.balance += amount

        from_account.save()
        to_account.save()

        Transaction.objects.create(
            user=request.user,
            account=from_account,
            type="debit",
            amount=amount,
            party=to_account.account_number,
            description="Internal transfer",
        )

        Transaction.objects.create(
            user=request.user,
            account=to_account,
            type="credit",
            amount=amount,
            party=from_account.account_number,
            description="Internal transfer",
        )

    return JsonResponse({"message": "Internal transfer successful"})


# ---------------- PLACEHOLDERS ----------------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def request_money_coming(request):
    return JsonResponse({"message": "Request money feature coming soon"})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def standing_instructions_coming(request):
    return JsonResponse({"message": "Standing instructions feature coming soon"})
