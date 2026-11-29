from decimal import Decimal
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction as db_transaction
from .models import BankAccount, Transaction, Announcement
from django.db.utils import OperationalError, ProgrammingError

def home(request):
    try:
        announcements = list(Announcement.objects.filter(is_active=True).order_by('-created_at')[:5])
    except (OperationalError, ProgrammingError):
        announcements = []
    return render(request, 'banking/index.html', {'announcements': announcements})

def register_view(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        pan = request.POST.get('pan')
        acc_type = request.POST.get('account_type', 'SAVINGS')
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username pehle se maujood hai!')
            return redirect('register')

        user = User.objects.create_user(
            username=username, email=email, password=password, first_name=full_name
        )
        account = BankAccount.objects.create(
            user=user, phone=phone, pan_number=pan, account_type=acc_type
        )
        Transaction.objects.create(
            account=account,
            txn_type='CREDIT',
            amount=Decimal('5000.00'),
            description='Welcome Account Opening Bonus'
        )
        messages.success(request, f'Account ban gaya! Aapka Account Number: {account.account_number}')
        return redirect('login')

    return render(request, 'banking/register.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Galat Username ya Password!')
    return render(request, 'banking/login.html')

def logout_view(request):
    logout(request)
    return redirect('home')

@login_required
def dashboard(request):
    account = request.user.account
    transactions = account.transactions.all()[:10]
    return render(request, 'banking/dashboard.html', {
        'account': account,
        'transactions': transactions
    })

@login_required
def transfer_money(request):
    if request.method == 'POST':
        receiver_acc_no = request.POST.get('receiver_account')
        amount = Decimal(request.POST.get('amount', '0'))
        remarks = request.POST.get('remarks', 'IMPS/NEFT Fund Transfer')
        sender_acc = request.user.account

        if amount <= 0:
            messages.error(request, 'Amount ₹1 ya usse zyada hona chahiye.')
            return redirect('dashboard')

        if sender_acc.balance < amount:
            messages.error(request, 'Insufficient Balance! Aapke account mein paryapt rashi nahi hai.')
            return redirect('dashboard')

        if sender_acc.account_number == receiver_acc_no:
            messages.error(request, 'Apne hi account mein transfer nahi kar sakte.')
            return redirect('dashboard')

        try:
            receiver_acc = BankAccount.objects.get(account_number=receiver_acc_no)
        except BankAccount.DoesNotExist:
            messages.error(request, 'Receiver Account Number galat hai!')
            return redirect('dashboard')

        with db_transaction.atomic():
            sender_acc.balance -= amount
            sender_acc.save()

            receiver_acc.balance += amount
            receiver_acc.save()

            Transaction.objects.create(
                account=sender_acc,
                txn_type='DEBIT',
                amount=amount,
                description=f'Transfer to {receiver_acc.user.first_name} ({receiver_acc_no}) - {remarks}'
            )
            Transaction.objects.create(
                account=receiver_acc,
                txn_type='CREDIT',
                amount=amount,
                description=f'Received from {sender_acc.user.first_name} ({sender_acc.account_number}) - {remarks}'
            )

        messages.success(request, f'₹{amount} safaltapurvak transfer ho gaye!')
    return redirect('dashboard')

@login_required
def toggle_card_block(request):
    account = request.user.account
    account.is_card_blocked = not account.is_card_blocked
    account.save()
    status = "Block" if account.is_card_blocked else "Unblock"
    messages.info(request, f'Aapka Debit Card {status} kar diya gaya hai.')
    return redirect('dashboard')

SERVICES_INFO = {
    'about-us': {
        'title': 'About Dev Bank',
        'category': 'Corporate Profile',
        'summary': 'Dev Bank offers digital savings accounts, IMPS/NEFT transfers, retail loans, and 24x7 net banking services.',
        'highlights': [
            '24x7 Net Banking & Instant Fund Transfers',
            'Zero-balance digital account onboarding workflow',
            'Transparent interest rates and customer support desk (1800-11-2211)',
        ],
        'cta_label': 'Open Account',
        'cta_url': 'register',
    },
    'investor-relations': {
        'title': 'Investor Relations',
        'category': 'Governance & Reports',
        'summary': 'Quarterly financial highlights, governance disclosures, and shareholder updates for Dev Bank.',
        'highlights': [
            'Quarterly performance & balance sheet summaries',
            'Corporate governance & audit committee disclosures',
            'Investor grievance & helpdesk contact details',
        ],
        'cta_label': 'Go to Dashboard',
        'cta_url': 'dashboard',
    },
    'grahak-setu': {
        'title': 'Grahak Setu & Customer Care',
        'category': 'Customer Support',
        'summary': 'Direct assistance for account queries, card controls, KYC updates, and complaint tracking.',
        'highlights': [
            'Toll-Free Helpline: 1800-11-2211',
            'Instant Debit Card Block / Unblock inside Dashboard',
            'Dedicated support for digital banking & transaction queries',
        ],
        'cta_label': 'Net Banking Login',
        'cta_url': 'login',
    },
    'feedback': {
        'title': 'Feedback & Grievance Redressal',
        'category': 'Customer Voice',
        'summary': 'Share suggestions or log a service request to improve your Dev Bank banking experience.',
        'highlights': [
            'Branch & digital banking service feedback',
            'Transaction & card issue escalation desk',
            'Timely resolution tracking for registered users',
        ],
        'cta_label': 'Login to Submit Query',
        'cta_url': 'login',
    },
    'nri-banking': {
        'title': 'NRI Banking Services',
        'category': 'NRI',
        'summary': 'Dedicated banking options, inward remittances, and account support for Non-Resident Indians.',
        'highlights': [
            'NRE / NRO account overview & repatriation guidance',
            'Fast international inward remittance support',
            'Remote account management via Net Banking',
        ],
        'cta_label': 'Open Account',
        'cta_url': 'register',
    },
    'business-banking': {
        'title': 'Business & SME Banking',
        'category': 'Business',
        'summary': 'Current accounts, working capital options, and payment solutions for startups and enterprises.',
        'highlights': [
            'Current Account for daily business transactions',
            'Bulk & instant fund transfers for vendors',
            'SME & startup growth support',
        ],
        'cta_label': 'Open Current Account',
        'cta_url': 'register',
    },
    'agri-rural': {
        'title': 'Agricultural & Rural Banking',
        'category': 'Agricultural & Rural',
        'summary': 'Financial inclusion, rural savings access, and crop/farm credit guidance.',
        'highlights': [
            'Accessible savings & rural branch outreach',
            'Seasonal agricultural credit & advisory',
            'Digital payment adoption for rural enterprises',
        ],
        'cta_label': 'Explore Services',
        'cta_url': 'home',
    },
    'international-banking': {
        'title': 'International Banking & Forex',
        'category': 'International Banking',
        'summary': 'Forex rates, cross-border remittances, and international card usage guidelines.',
        'highlights': [
            'Foreign exchange & remittance service summary',
            'International debit/credit usage controls',
            'Compliance & documentation checklist',
        ],
        'cta_label': 'Login to Net Banking',
        'cta_url': 'login',
    },
    'dev-green': {
        'title': 'Dev Green Initiative',
        'category': 'Sustainability',
        'summary': 'Paperless digital banking, green financing, and eco-friendly banking operations.',
        'highlights': [
            '100% paperless digital onboarding & e-statements',
            'Support for renewable & sustainable projects',
            'Lower carbon footprint through digital channels',
        ],
        'cta_label': 'Start Paperless Account',
        'cta_url': 'register',
    },
    'investments-deposits': {
        'title': 'Investments & Deposits',
        'category': 'Deposits & Wealth',
        'summary': 'Fixed Deposits, Recurring Deposits, and savings options with competitive interest rates.',
        'highlights': [
            'Fixed Deposit (FD) tenures from 7 days to 10 years',
            'Monthly Recurring Deposit (RD) plans',
            'Safe & predictable return options',
        ],
        'cta_label': 'Open Savings Account',
        'cta_url': 'register',
    },
    'dev-rewardz': {
        'title': 'Dev Rewardz',
        'category': 'Rewards Program',
        'summary': 'Earn reward points on eligible card spends, bill payments, and digital transactions.',
        'highlights': [
            '2X reward points on select debit/POS spends',
            'Easy redemption against vouchers & banking offers',
            'Instant reward tracking with your account',
        ],
        'cta_label': 'View Account',
        'cta_url': 'dashboard',
    },
    'info-services': {
        'title': 'Information & Services',
        'category': 'Customer Information',
        'summary': 'Service charges, interest rates, KYC rules, safety advisories, and downloadable forms.',
        'highlights': [
            'Savings: 3.00% p.a. | FD (1-2 Yrs): 7.10% p.a. | Home Loan: from 8.40% p.a.',
            'PAN & Aadhaar linking and KYC update guidelines',
            'Security tips: Never share OTP, PIN, or password',
        ],
        'cta_label': 'Go to Dashboard',
        'cta_url': 'dashboard',
    },
}


def service_detail(request, slug):
    service = SERVICES_INFO.get(slug)
    if not service:
        readable_title = slug.replace('-', ' ').title()
        service = {
            'title': readable_title,
            'category': 'Dev Bank Services',
            'summary': f'Information and assistance for {readable_title} at Dev Bank.',
            'highlights': [
                'Available 24x7 through Dev Bank digital channels',
                'Managed securely with your Dev Bank Net Banking profile',
                'For further help, call Customer Care at 1800-11-2211',
            ],
            'cta_label': 'Go to Dashboard',
            'cta_url': 'dashboard',
        }
    return render(request, 'banking/service_page.html', {'service': service, 'slug': slug})