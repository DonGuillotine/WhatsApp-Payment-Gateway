from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Transaction(db.Model):
    __tablename__ = 'transaction'
    __table_args__ = (
        db.Index('ix_transaction_reference', 'reference'),
        db.Index('ix_transaction_phone_number', 'phone_number'),
        db.Index('ix_transaction_status', 'status'),
    )

    id = db.Column(db.Integer, primary_key=True)
    phone_number = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), nullable=False)
    reference = db.Column(db.String(50), unique=True, nullable=False)
    flw_ref = db.Column(db.String(50), nullable=True)
    tx_ref = db.Column(db.String(50), nullable=True)
    payment_link = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), default='PENDING')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<Transaction {self.reference}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'phone_number': self.phone_number,
            'amount': self.amount,
            'currency': self.currency,
            'reference': self.reference,
            'flw_ref': self.flw_ref,
            'tx_ref': self.tx_ref,
            'payment_link': self.payment_link,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
