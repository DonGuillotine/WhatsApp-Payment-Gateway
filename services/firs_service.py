import re
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class FIRSService:
    """Service to handle FIRS-specific business logic"""
    
    def __init__(self):
        # Simple in-memory TIN database for MVP
        self.sample_tins = {
            "1234567890": {
                "name": "John Doe",
                "status": "Active",
                "address": "123 Main St, Abuja",
                "registration_date": "2020-01-15"
            },
            "9876543210": {
                "name": "Jane Smith",
                "status": "Active",
                "address": "456 High St, Lagos",
                "registration_date": "2019-05-22"
            }
        }
    
    def validate_tin_format(self, tin):
        """Validate TIN format (simple check for 10-digit number)"""
        return bool(re.match(r'^\d{10}$', tin))
    
    def verify_tin(self, tin):
        """Verify if a TIN exists and return details"""
        if not self.validate_tin_format(tin):
            return {
                "valid": False,
                "message": "This is not a valid TIN. TIN should be a 10-digit number."
            }
        
        # Check if TIN exists in our sample database
        if tin in self.sample_tins:
            return {
                "valid": True,
                "exists": True,
                "details": self.sample_tins[tin]
            }
        else:
            return {
                "valid": True,
                "exists": False,
                "message": "TIN not found in our records."
            }
    
    def get_faq_answer(self, category, question=None):
        """Get FAQ answers by category"""
        faqs = {
            "1": {  # General Tax
                "title": "General Tax FAQs",
                "content": (
                    "*What is a TIN?*\n"
                    "A Tax Identification Number (TIN) is a unique identifier assigned to taxpayers "
                    "for tax administration purposes.\n\n"
                    "*Who needs to register for a TIN?*\n"
                    "All individuals and businesses engaged in earning income in Nigeria are required "
                    "to register for a TIN.\n\n"
                    "*How do I register for a TIN?*\n"
                    "You can register for a TIN through the FIRS TaxPro Max portal or visit the nearest FIRS office."
                )
            },
            "2": {  # Administration
                "title": "Administration FAQs",
                "content": (
                    "*What is the tax year in Nigeria?*\n"
                    "The tax year in Nigeria runs from January 1 to December 31.\n\n"
                    "*When are tax returns due?*\n"
                    "For individuals, tax returns are due by March 31 following the end of the tax year. "
                    "For companies, returns are due 6 months after the company's financial year-end.\n\n"
                    "*What happens if I file late?*\n"
                    "Late filing may result in penalties and interest charges on unpaid taxes."
                )
            },
            "3": {  # Personal Income Tax
                "title": "Personal Income Tax FAQs",
                "content": (
                    "*What is Personal Income Tax?*\n"
                    "Personal Income Tax (PIT) is a tax levied on the income of individuals, including "
                    "employment income, business income, and investment income.\n\n"
                    "*What is the Personal Income Tax rate?*\n"
                    "PIT rates are progressive, ranging from 7% to 24% based on income bands.\n\n"
                    "*Are there any exemptions from Personal Income Tax?*\n"
                    "Yes, certain allowances and reliefs are exempt, including consolidated relief allowance, "
                    "pension contributions, and national housing fund contributions."
                )
            },
            "4": {  # Withholding Tax
                "title": "Withholding Tax FAQs",
                "content": (
                    "*What is Withholding Tax?*\n"
                    "Withholding Tax (WHT) is an advance payment of income tax, deducted at source "
                    "when making certain payments.\n\n"
                    "*What are the WHT rates?*\n"
                    "WHT rates vary by type of payment, ranging from 5% to 10%.\n\n"
                    "*When should WHT be remitted?*\n"
                    "WHT should be remitted to the FIRS within 21 days of deduction."
                )
            },
            "5": {  # Value Added Tax
                "title": "Value Added Tax FAQs",
                "content": (
                    "*What is VAT?*\n"
                    "Value Added Tax (VAT) is a consumption tax placed on a product whenever value is added "
                    "at each stage of the supply chain.\n\n"
                    "*What is the current VAT rate in Nigeria?*\n"
                    "The current VAT rate in Nigeria is 7.5%.\n\n"
                    "*Which items are exempt from VAT?*\n"
                    "Essential items like medical supplies, basic food items, educational materials, and some "
                    "financial services are exempt from VAT."
                )
            },
            "6": {  # Tax Audit Process
                "title": "Tax Audit Process FAQs",
                "content": (
                    "*What is a tax audit?*\n"
                    "A tax audit is an examination of tax returns and financial records to ensure tax "
                    "compliance with relevant tax laws.\n\n"
                    "*How often does FIRS conduct tax audits?*\n"
                    "FIRS typically conducts routine audits every 6 years, but risk-based audits may "
                    "occur more frequently.\n\n"
                    "*What should I do if I receive a tax audit notice?*\n"
                    "Gather all relevant financial records, contact your tax consultant, and cooperate "
                    "with the FIRS audit team."
                )
            }
        }
        
        if category in faqs:
            return faqs[category]
        else:
            return {
                "title": "FAQ Error",
                "content": "Sorry, that FAQ category was not found. Please select a number between 1 and 6."
            }
