from flask import Blueprint, request, jsonify, session
from datetime import datetime
from ..models.admin import PaymentSettings, Revenue, db
from .admin_auth import admin_required, super_admin_required

admin_payments_bp = Blueprint('admin_payments', __name__)

@admin_payments_bp.route('/api/admin/payment-settings', methods=['GET'])
@admin_required
def get_payment_settings():
    try:
        settings = PaymentSettings.query.filter_by(is_active=True).first()
        
        if settings:
            return jsonify({
                'payment_settings': settings.to_dict()
            }), 200
        else:
            return jsonify({
                'payment_settings': None,
                'message': 'No payment settings configured'
            }), 200
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_payments_bp.route('/api/admin/payment-settings', methods=['POST'])
@super_admin_required
def update_payment_settings():
    try:
        data = request.get_json()
        admin_id = session['admin_id']
        
        # Deactivate existing settings
        PaymentSettings.query.update({'is_active': False})
        
        # Create new payment settings
        settings = PaymentSettings(
            bank_name=data.get('bank_name'),
            account_holder_name=data.get('account_holder_name'),
            account_number=data.get('account_number'),
            routing_number=data.get('routing_number'),
            swift_code=data.get('swift_code'),
            paypal_email=data.get('paypal_email'),
            stripe_account_id=data.get('stripe_account_id'),
            razorpay_account_id=data.get('razorpay_account_id'),
            updated_by=admin_id
        )
        
        db.session.add(settings)
        db.session.commit()
        
        return jsonify({
            'message': 'Payment settings updated successfully',
            'payment_settings': settings.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_payments_bp.route('/api/admin/revenue/summary', methods=['GET'])
@admin_required
def get_revenue_summary():
    try:
        from sqlalchemy import func, extract
        
        # Get date range parameters
        year = request.args.get('year', datetime.utcnow().year, type=int)
        month = request.args.get('month', type=int)
        
        # Base query for completed transactions
        base_query = Revenue.query.filter_by(status='completed')
        
        if month:
            # Monthly summary
            monthly_revenue = base_query.filter(
                extract('year', Revenue.created_at) == year,
                extract('month', Revenue.created_at) == month
            ).with_entities(func.sum(Revenue.amount)).scalar() or 0
            
            # Daily breakdown for the month
            daily_breakdown = db.session.query(
                extract('day', Revenue.created_at).label('day'),
                func.sum(Revenue.amount).label('amount'),
                func.count(Revenue.id).label('transactions')
            ).filter(
                extract('year', Revenue.created_at) == year,
                extract('month', Revenue.created_at) == month,
                Revenue.status == 'completed'
            ).group_by(extract('day', Revenue.created_at)).all()
            
            return jsonify({
                'period': f'{year}-{month:02d}',
                'total_revenue': float(monthly_revenue),
                'daily_breakdown': [
                    {
                        'day': int(day),
                        'amount': float(amount),
                        'transactions': transactions
                    }
                    for day, amount, transactions in daily_breakdown
                ]
            }), 200
        else:
            # Yearly summary
            yearly_revenue = base_query.filter(
                extract('year', Revenue.created_at) == year
            ).with_entities(func.sum(Revenue.amount)).scalar() or 0
            
            # Monthly breakdown for the year
            monthly_breakdown = db.session.query(
                extract('month', Revenue.created_at).label('month'),
                func.sum(Revenue.amount).label('amount'),
                func.count(Revenue.id).label('transactions')
            ).filter(
                extract('year', Revenue.created_at) == year,
                Revenue.status == 'completed'
            ).group_by(extract('month', Revenue.created_at)).all()
            
            return jsonify({
                'period': str(year),
                'total_revenue': float(yearly_revenue),
                'monthly_breakdown': [
                    {
                        'month': int(month),
                        'amount': float(amount),
                        'transactions': transactions
                    }
                    for month, amount, transactions in monthly_breakdown
                ]
            }), 200
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_payments_bp.route('/api/admin/revenue/plans', methods=['GET'])
@admin_required
def get_revenue_by_plans():
    try:
        from sqlalchemy import func
        
        # Revenue breakdown by plan
        plan_revenue = db.session.query(
            Revenue.plan_name,
            func.sum(Revenue.amount).label('total_amount'),
            func.count(Revenue.id).label('total_transactions'),
            func.avg(Revenue.amount).label('average_amount')
        ).filter_by(status='completed').group_by(Revenue.plan_name).all()
        
        return jsonify({
            'plan_revenue': [
                {
                    'plan_name': plan_name,
                    'total_amount': float(total_amount),
                    'total_transactions': total_transactions,
                    'average_amount': float(average_amount)
                }
                for plan_name, total_amount, total_transactions, average_amount in plan_revenue
            ]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_payments_bp.route('/api/admin/revenue/export', methods=['GET'])
@admin_required
def export_revenue_data():
    try:
        from datetime import datetime, timedelta
        import csv
        import io
        
        # Get date range
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
        else:
            start_date = datetime.utcnow() - timedelta(days=30)
            
        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
        else:
            end_date = datetime.utcnow()
        
        # Query revenue data
        revenue_data = Revenue.query.filter(
            Revenue.created_at >= start_date,
            Revenue.created_at <= end_date
        ).order_by(Revenue.created_at.desc()).all()
        
        # Create CSV data
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            'Date', 'User ID', 'Plan Name', 'Amount', 'Currency',
            'Payment Method', 'Transaction ID', 'Status'
        ])
        
        # Write data
        for revenue in revenue_data:
            writer.writerow([
                revenue.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                revenue.user_id,
                revenue.plan_name,
                revenue.amount,
                revenue.currency,
                revenue.payment_method,
                revenue.transaction_id,
                revenue.status
            ])
        
        csv_data = output.getvalue()
        output.close()
        
        return jsonify({
            'csv_data': csv_data,
            'filename': f'revenue_export_{start_date.strftime("%Y%m%d")}_{end_date.strftime("%Y%m%d")}.csv'
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_payments_bp.route('/api/admin/revenue/refund/<int:revenue_id>', methods=['POST'])
@super_admin_required
def process_refund(revenue_id):
    try:
        data = request.get_json()
        reason = data.get('reason', 'Admin refund')
        
        revenue = Revenue.query.get_or_404(revenue_id)
        
        if revenue.status == 'refunded':
            return jsonify({'error': 'Transaction already refunded'}), 400
        
        if revenue.status != 'completed':
            return jsonify({'error': 'Can only refund completed transactions'}), 400
        
        # Update revenue status
        revenue.status = 'refunded'
        
        # Update user premium status if needed
        from ..models.user import User
        user = User.query.get(revenue.user_id)
        if user and user.is_premium:
            # Check if user has other active subscriptions
            active_subscriptions = Revenue.query.filter(
                Revenue.user_id == user.id,
                Revenue.status == 'completed',
                Revenue.subscription_end > datetime.utcnow()
            ).count()
            
            if active_subscriptions == 0:
                user.is_premium = False
                user.premium_expires_at = None
        
        db.session.commit()
        
        return jsonify({
            'message': 'Refund processed successfully',
            'revenue': revenue.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_payments_bp.route('/api/admin/payments/test-transaction', methods=['POST'])
@admin_required
def create_test_transaction():
    try:
        data = request.get_json()
        
        # Create test revenue record
        revenue = Revenue(
            user_id=data.get('user_id', 1),
            plan_name=data.get('plan_name', 'Test Plan'),
            amount=data.get('amount', 9.99),
            currency=data.get('currency', 'USD'),
            payment_method='test',
            transaction_id=f'test_{datetime.utcnow().strftime("%Y%m%d%H%M%S")}',
            status='completed',
            subscription_start=datetime.utcnow(),
            subscription_end=datetime.utcnow() + timedelta(days=30)
        )
        
        db.session.add(revenue)
        db.session.commit()
        
        return jsonify({
            'message': 'Test transaction created successfully',
            'revenue': revenue.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

