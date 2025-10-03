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
from django.utils import timezone
import pytz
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
        # Title style - reduced font size and spacing
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=14,
            spaceAfter=10,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )

        # Subtitle style - reduced font size and spacing
        self.subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=10,
            spaceAfter=8,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )

        # Header style - reduced font size and spacing
        self.header_style = ParagraphStyle(
            'CustomHeader',
            parent=self.styles['Heading3'],
            fontSize=11,
            spaceAfter=6,
            textColor=colors.darkblue
        )

        # Normal text style - reduced font size and spacing
        self.normal_style = ParagraphStyle(
            'CustomNormal',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceAfter=3
        )

        # Bold text style - reduced font size and spacing
        self.bold_style = ParagraphStyle(
            'CustomBold',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceAfter=3,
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
            rightMargin=50,
            leftMargin=50,
            topMargin=50,
            bottomMargin=50
        )
        
        # Build the PDF content
        story = []
        
        # Add company header
        story.extend(self._create_company_header())
        story.append(Spacer(1, 6))

        # Add invoice title
        story.extend(self._create_invoice_title(purchase_order))
        story.append(Spacer(1, 6))

        # Add supplier and company details
        story.extend(self._create_parties_section(purchase_order))
        story.append(Spacer(1, 6))

        # Add order details
        story.extend(self._create_order_details(purchase_order))
        story.append(Spacer(1, 6))

        # Add items table
        story.extend(self._create_items_table(purchase_order))
        story.append(Spacer(1, 6))

        # Add totals section
        story.extend(self._create_totals_section(purchase_order))
        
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

        # Company name - with unit on next line
        elements.append(Paragraph("AGRA ROLLER FLOUR MILLS<br/>Unit of Raj Narain Pratap Narain Rolling Enterprises Private Limited", self.title_style))

        # Company subtitle
        elements.append(Paragraph("Purchase Order", self.subtitle_style))

        # Company address and details - formatted as requested
        company_address = [
            "Mathura Road Artoni,<br/>Agra - 282007",
            "Email: agraroller@gmail.com",
            "GST No: 09AABCR2102C1Z3 | PAN: AABCR2102C"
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
        
        return elements
    
    def _create_parties_section(self, purchase_order):
        """Create the parties section (supplier and company details)."""
        elements = []
        
        # Section header
        elements.append(Paragraph("PARTY DETAILS", self.header_style))
        elements.append(Spacer(1, 3))
        
        # Create a table for party details
        supplier = purchase_order.supplier

        # Create paragraph style for wrapping text in table cells
        cell_style = ParagraphStyle(
            'CellText',
            parent=self.normal_style,
            fontSize=8,
            spaceAfter=2,
            wordWrap='CJK'
        )

        # Format supplier address with proper wrapping
        supplier_address = supplier.address or 'N/A'
        if len(supplier_address) > 50:  # If address is long, add line breaks
            # Split long addresses at comma or after certain length
            import textwrap
            wrapped_address = textwrap.fill(supplier_address, width=40, break_long_words=False)
        else:
            wrapped_address = supplier_address

        party_data = [
            [Paragraph('SUPPLIER DETAILS', self.bold_style), Paragraph('COMPANY DETAILS', self.bold_style)],
            ['', ''],
            [Paragraph(f"Name: {supplier.name}", cell_style), Paragraph("Name: AGRA ROLLER FLOUR MILLS", cell_style)],
            [Paragraph(f"License No: {supplier.license_no}", cell_style), Paragraph("Address: Mathura Road Artoni,<br/>Agra - 282007", cell_style)],
            [Paragraph(f"Phone: {supplier.phone or 'N/A'}", cell_style), Paragraph("Phone: -", cell_style)],
            [Paragraph(f"GST No: {supplier.gst_no or 'N/A'}", cell_style), Paragraph("Email: agraroller@gmail.com", cell_style)],
            [Paragraph(f"Address: {wrapped_address}", cell_style), Paragraph("GST No: 09AABCR2102C1Z3", cell_style)],
            [Paragraph(f"Mandi Samiti: {supplier.mandi_samiti_name or 'N/A'}", cell_style), Paragraph("PAN: AABCR2102C", cell_style)]
        ]

        # Create table with proper column widths
        party_table = Table(party_data, colWidths=[3.3*inch, 3.3*inch])
        party_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
            ('TOPPADDING', (0, 1), (-1, -1), 4),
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
        elements.append(Spacer(1, 3))
        
        # Convert created_at to IST
        ist = pytz.timezone('Asia/Kolkata')
        created_at_ist = purchase_order.created_at.astimezone(ist)

        # Order summary table
        summary_data = [
            ['PO Number', purchase_order.po_no],
            ['PO Date', purchase_order.po_date.strftime("%B %d, %Y")],
            ['Created By', purchase_order.created_by.name],
            ['Created On', created_at_ist.strftime("%B %d, %Y at %I:%M %p IST")]
        ]
        
        # Create table
        summary_table = Table(summary_data, colWidths=[1.8*inch, 5*inch])
        summary_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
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
        elements.append(Spacer(1, 3))
        
        # Get order items
        order_items = purchase_order.order_items.all().select_related('product')
        
        if not order_items:
            elements.append(Paragraph("No items found in this purchase order.", self.normal_style))
            return elements
        
        # Table headers
        headers = ['S.No', 'Product Name', 'Quantity (quintals)', 'Rate (Rs.)', 'Total Value (Rs.)']
        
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
        items_table = Table(table_data, colWidths=[0.4*inch, 2.8*inch, 1.3*inch, 1.3*inch, 1.3*inch])
        items_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),  # Product name left aligned
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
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
        elements.append(Spacer(1, 3))
        
        # Calculate totals from order items
        order_items = purchase_order.order_items.all()
        total_quantity = sum(item.quantity for item in order_items)
        total_amount = sum(item.total_value for item in order_items)
        
        # Totals table
        totals_data = [
            ['Total Quantity', f"{total_quantity:,.2f} quintals"],
            ['Total Amount', f"Rs.{total_amount:,.2f}"],
            ['', ''],
            ['GRAND TOTAL', f"Rs.{total_amount:,.2f}"]
        ]
        
        # Create table
        totals_table = Table(totals_data, colWidths=[3.5*inch, 2*inch])
        totals_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('GRID', (0, 0), (-1, -2), 1, colors.black),  # No grid for empty row
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightblue),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 12),
        ]))
        
        elements.append(totals_table)
        
        return elements
    
