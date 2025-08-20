import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from django.http import HttpResponse
from django.conf import settings
import os


class PurchaseOrderInvoiceGenerator:
    """
    Service class for generating PDF invoices for purchase orders.
    """
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles for the invoice."""
        # Title style
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )
        
        # Subtitle style
        self.subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=16,
            spaceAfter=20,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )
        
        # Header style
        self.header_style = ParagraphStyle(
            'CustomHeader',
            parent=self.styles['Heading3'],
            fontSize=14,
            spaceAfter=10,
            textColor=colors.darkblue
        )
        
        # Normal text style
        self.normal_style = ParagraphStyle(
            'CustomNormal',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=6
        )
        
        # Bold text style
        self.bold_style = ParagraphStyle(
            'CustomBold',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=6,
            fontName='Helvetica-Bold'
        )
    
    def generate_invoice_pdf(self, purchase_order):
        """
        Generate a PDF invoice for the given purchase order.
        
        Args:
            purchase_order: PurchaseOrder instance
            
        Returns:
            HttpResponse with PDF content
        """
        # Create the PDF document
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        # Build the PDF content
        story = []
        
        # Add company header
        story.extend(self._create_company_header())
        story.append(Spacer(1, 20))
        
        # Add invoice title
        story.extend(self._create_invoice_title(purchase_order))
        story.append(Spacer(1, 20))
        
        # Add supplier and company details
        story.extend(self._create_parties_section(purchase_order))
        story.append(Spacer(1, 20))
        
        # Add order details
        story.extend(self._create_order_details(purchase_order))
        story.append(Spacer(1, 20))
        
        # Add items table
        story.extend(self._create_items_table(purchase_order))
        story.append(Spacer(1, 20))
        
        # Add totals section
        story.extend(self._create_totals_section(purchase_order))
        story.append(Spacer(1, 30))
        
        # Add terms and conditions
        story.extend(self._create_terms_section())
        
        # Build the PDF
        doc.build(story)
        
        # Get the PDF content
        pdf_content = buffer.getvalue()
        buffer.close()
        
        # Create HTTP response
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="PO_{purchase_order.po_no}_Invoice.pdf"'
        response.write(pdf_content)
        
        return response
    
    def _create_company_header(self):
        """Create the company header section."""
        elements = []
        
        # Company name
        elements.append(Paragraph("AGRA ROLLERS", self.title_style))
        
        # Company subtitle
        elements.append(Paragraph("Purchase Order Invoice", self.subtitle_style))
        
        # Company address (you can customize this)
        company_address = [
            "123 Industrial Area, Agra, Uttar Pradesh",
            "Phone: +91-562-1234567 | Email: info@agrarollers.com",
            "GST No: 09AABCA1234A1Z5 | PAN: AABCA1234A"
        ]
        
        for line in company_address:
            elements.append(Paragraph(line, self.normal_style))
        
        return elements
    
    def _create_invoice_title(self, purchase_order):
        """Create the invoice title section."""
        elements = []
        
        # Invoice title with PO number
        title_text = f"PURCHASE ORDER - {purchase_order.po_no}"
        elements.append(Paragraph(title_text, self.header_style))
        
        # Date information
        po_date = purchase_order.po_date.strftime("%B %d, %Y")
        elements.append(Paragraph(f"Date: {po_date}", self.normal_style))
        
        if purchase_order.delivery_date:
            delivery_date = purchase_order.delivery_date.strftime("%B %d, %Y")
            elements.append(Paragraph(f"Delivery Date: {delivery_date}", self.normal_style))
        
        elements.append(Paragraph(f"Status: {purchase_order.status}", self.normal_style))
        
        return elements
    
    def _create_parties_section(self, purchase_order):
        """Create the parties section (supplier and company details)."""
        elements = []
        
        # Section header
        elements.append(Paragraph("PARTY DETAILS", self.header_style))
        elements.append(Spacer(1, 10))
        
        # Create a table for party details
        supplier = purchase_order.supplier
        
        party_data = [
            ['SUPPLIER DETAILS', 'COMPANY DETAILS'],
            ['', ''],
            [f"Name: {supplier.name}", "Name: AGRA ROLLERS"],
            [f"License No: {supplier.license_no}", "Address: 123 Industrial Area"],
            [f"GST No: {supplier.gst_no or 'N/A'}", "Agra, Uttar Pradesh"],
            [f"Phone: {supplier.phone or 'N/A'}", "Phone: +91-562-1234567"],
            [f"Address: {supplier.address or 'N/A'}", "Email: info@agrarollers.com"],
            ['', ''],
            [f"Mandi Samiti: {supplier.mandi_samiti_name or 'N/A'}", "GST No: 09AABCA1234A1Z5"]
        ]
        
        # Create table
        party_table = Table(party_data, colWidths=[4*inch, 4*inch])
        party_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
        ]))
        
        elements.append(party_table)
        
        return elements
    
    def _create_order_details(self, purchase_order):
        """Create the order details section."""
        elements = []
        
        # Section header
        elements.append(Paragraph("ORDER SUMMARY", self.header_style))
        elements.append(Spacer(1, 10))
        
        # Order summary table
        summary_data = [
            ['PO Number', purchase_order.po_no],
            ['PO Date', purchase_order.po_date.strftime("%B %d, %Y")],
            ['Created By', purchase_order.created_by.name],
            ['Created On', purchase_order.created_at.strftime("%B %d, %Y at %I:%M %p")]
        ]
        
        # Create table
        summary_table = Table(summary_data, colWidths=[2*inch, 6*inch])
        summary_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ]))
        
        elements.append(summary_table)
        
        return elements
    
    def _create_items_table(self, purchase_order):
        """Create the items table section."""
        elements = []
        
        # Section header
        elements.append(Paragraph("ORDER ITEMS", self.header_style))
        elements.append(Spacer(1, 10))
        
        # Get order items
        order_items = purchase_order.order_items.all().select_related('product')
        
        if not order_items:
            elements.append(Paragraph("No items found in this purchase order.", self.normal_style))
            return elements
        
        # Table headers
        headers = ['S.No', 'Product Name', 'Quantity (quintals)', 'Rate (₹)', 'Total Value (₹)']
        
        # Table data
        table_data = [headers]
        
        for index, item in enumerate(order_items, 1):
            row = [
                str(index),
                item.product.name,
                f"{item.quantity:,.2f}",
                f"{item.rate:,.2f}",
                f"{item.total_value:,.2f}"
            ]
            table_data.append(row)
        
        # Create table
        items_table = Table(table_data, colWidths=[0.5*inch, 3*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        items_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),  # Product name left aligned
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
        ]))
        
        elements.append(items_table)
        
        return elements
    
    def _create_totals_section(self, purchase_order):
        """Create the totals section."""
        elements = []
        
        # Section header
        elements.append(Paragraph("TOTAL SUMMARY", self.header_style))
        elements.append(Spacer(1, 10))
        
        # Calculate totals from order items
        order_items = purchase_order.order_items.all()
        total_quantity = sum(item.quantity for item in order_items)
        total_amount = sum(item.total_value for item in order_items)
        
        # Totals table
        totals_data = [
            ['Total Quantity', f"{total_quantity:,.2f} quintals"],
            ['Total Amount', f"₹{total_amount:,.2f}"],
            ['', ''],
            ['GRAND TOTAL', f"₹{total_amount:,.2f}"]
        ]
        
        # Create table
        totals_table = Table(totals_data, colWidths=[4*inch, 2*inch])
        totals_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -2), 1, colors.black),  # No grid for empty row
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightblue),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 14),
        ]))
        
        elements.append(totals_table)
        
        return elements
    
    def _create_terms_section(self):
        """Create the terms and conditions section."""
        elements = []
        
        # Section header
        elements.append(Paragraph("TERMS AND CONDITIONS", self.header_style))
        elements.append(Spacer(1, 10))
        
        # Terms content
        terms = [
            "1. Payment terms: Net 30 days from invoice date",
            "2. Delivery: As per agreed delivery schedule",
            "3. Quality: All materials must meet specified quality standards",
            "4. Returns: Defective materials will be accepted within 7 days",
            "5. Force Majeure: Neither party shall be liable for delays due to circumstances beyond control",
            "6. Governing Law: This agreement is governed by the laws of India",
            "7. Disputes: Any disputes shall be resolved through mutual discussion or arbitration"
        ]
        
        for term in terms:
            elements.append(Paragraph(term, self.normal_style))
        
        elements.append(Spacer(1, 20))
        
        # Footer
        footer_text = "This is a computer generated document and does not require a signature."
        elements.append(Paragraph(footer_text, ParagraphStyle(
            'Footer',
            parent=self.styles['Normal'],
            fontSize=8,
            alignment=TA_CENTER,
            textColor=colors.grey
        )))
        
        return elements
