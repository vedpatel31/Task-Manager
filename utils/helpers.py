import io
import string
import secrets
from datetime import datetime, timedelta

def get_india_time():
    """
    Get current India Standard Time (IST, UTC+5:30) as naive datetime.
    """
    return datetime.utcnow() + timedelta(hours=5, minutes=30)
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_temp_password(length=12):
    """
    Generate a secure, random temporary password containing uppercase,
    lowercase, digits, and special characters.
    """
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    while True:
        password = ''.join(secrets.choice(alphabet) for i in range(length))
        # Ensure it has at least one lowercase, one uppercase, one digit, and one special char
        if (any(c.islower() for c in password)
                and any(c.isupper() for c in password)
                and any(c.isdigit() for c in password)
                and any(c in "!@#$%^&*" for c in password)):
            break
    return password

def format_datetime(dt):
    """
    Format a datetime object to a readable string.
    """
    if not dt:
        return "N/A"
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt)
        except ValueError:
            return dt
    return dt.strftime("%Y-%m-%d %H:%M")

def export_tasks_excel(tasks):
    """
    Export a list of Task objects to an Excel spreadsheet using openpyxl directly.
    Returns a BytesIO stream.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Tasks"
    
    # Headers
    headers = ["Task Title", "Description", "Priority", "Category", "Deadline", "Status", "Assigned User", "Created At"]
    ws.append(headers)
    
    # Styling headers
    header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid") # Primary Blue
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        
    for task in tasks:
        ws.append([
            task.title,
            task.description,
            task.priority,
            task.category,
            format_datetime(task.deadline),
            task.status,
            task.assigned_user or "Unassigned",
            format_datetime(task.created_at)
        ])
        
    # Auto-fit columns
    for col in ws.columns:
        max_len = 0
        for cell in col:
            val_str = str(cell.value or '')
            if len(val_str) > max_len:
                max_len = len(val_str)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 10)
        
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output

def export_tasks_pdf(tasks):
    """
    Export a list of Task objects to a PDF document using ReportLab.
    Returns a BytesIO stream.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )
    
    story = []
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=24,
        leading=28,
        textColor=colors.HexColor('#2563EB'), # Primary blue
        spaceAfter=15
    )
    
    meta_style = ParagraphStyle(
        'DocMeta',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#475569'),
        spaceAfter=25
    )
    
    cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontSize=8,
        leading=10
    )
    
    header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontSize=9,
        leading=11,
        textColor=colors.white,
        fontName='Helvetica-Bold'
    )
    
    # Title & Metadata
    story.append(Paragraph("Smart Task Manager Pro - Task Export", title_style))
    story.append(Paragraph(f"Generated on: {get_india_time().strftime('%Y-%m-%d %H:%M:%S IST')} | Total Tasks: {len(tasks)}", meta_style))
    
    # Table data
    # Columns: Title, Priority, Category, Deadline, Status, Assigned User
    table_data = [
        [
            Paragraph("Title", header_style),
            Paragraph("Priority", header_style),
            Paragraph("Category", header_style),
            Paragraph("Deadline", header_style),
            Paragraph("Status", header_style),
            Paragraph("Assigned", header_style)
        ]
    ]
    
    for task in tasks:
        # Wrap title in Paragraph to allow auto wrapping
        title_p = Paragraph(task.title, cell_style)
        priority_p = Paragraph(task.priority, cell_style)
        category_p = Paragraph(task.category, cell_style)
        deadline_p = Paragraph(format_datetime(task.deadline), cell_style)
        status_p = Paragraph(task.status, cell_style)
        assigned_p = Paragraph(task.assigned_user or "Unassigned", cell_style)
        
        table_data.append([title_p, priority_p, category_p, deadline_p, status_p, assigned_p])
        
    # Column Widths (total margin is 80, letter width is 612, so printable width is 532)
    col_widths = [150, 60, 60, 100, 70, 92]
    
    task_table = Table(table_data, colWidths=col_widths, repeatRows=1)
    
    # Styling Table
    t_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')), # Dark slate background for header
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ])
    
    # Alternating row background
    for i in range(1, len(tasks) + 1):
        if i % 2 == 0:
            t_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#F8FAFC'))
            
    task_table.setStyle(t_style)
    story.append(task_table)
    
    doc.build(story)
    buffer.seek(0)
    return buffer
