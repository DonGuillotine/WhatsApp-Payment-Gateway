from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from models.transaction import db

class UserSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    phone_number = db.Column(db.String(20), unique=True, nullable=False)
    current_state = db.Column(db.String(20), default='MAIN_MENU')  # Current conversation state
    context = db.Column(db.JSON, nullable=True)  # Store additional context data
    last_interaction = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<UserSession {self.phone_number}>'

    @staticmethod
    def get_or_create(phone_number):
        """Get existing session for phone number or create a new one"""
        session = UserSession.query.filter_by(phone_number=phone_number).first()
        if not session:
            session = UserSession(phone_number=phone_number)
            db.session.add(session)
            db.session.commit()
        return session
    
    def update_state(self, new_state, context=None):
        """Update the user's current state and optionally the context"""
        self.current_state = new_state
        if context:
            self.context = context
        self.last_interaction = datetime.utcnow()
        db.session.commit()
        return self
