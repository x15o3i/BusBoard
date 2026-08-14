import markdown
from xhtml2pdf import pisa
import sys

def convert_md_to_pdf(md_file_path, pdf_file_path):
    print(f"Reading {md_file_path}...")
    with open(md_file_path, 'r', encoding='utf-8') as f:
        md_content = f.read()
    
    # Convert markdown to html with extra extensions for tables and code blocks
    print("Converting Markdown to HTML...")
    html_content = markdown.markdown(md_content, extensions=['extra', 'tables', 'fenced_code'])
    
    # Add premium CSS styles for xhtml2pdf (simplified page rules to avoid parser crashes)
    styled_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        @page {{
            size: letter;
            margin: 2.5cm 2cm 2.5cm 2cm;
        }}
        #footer {{
            position: fixed;
            bottom: -1.5cm;
            left: 0;
            right: 0;
            height: 1cm;
            text-align: right;
            font-size: 8pt;
            color: #555555;
            font-family: 'Helvetica', sans-serif;
            border-top: 1px solid #cbd5e0;
            padding-top: 4px;
        }}
        body {{
            font-family: 'Helvetica', 'Arial', sans-serif;
            color: #1a202c;
            line-height: 1.5;
            font-size: 10pt;
        }}
        h1 {{
            font-size: 22pt;
            color: #011b44;
            border-bottom: 2px solid #011b44;
            padding-bottom: 8px;
            margin-top: 0;
            margin-bottom: 20px;
        }}
        h2 {{
            font-size: 14pt;
            color: #0e60e2;
            margin-top: 25px;
            margin-bottom: 12px;
            border-bottom: 1px solid #e2e8f0;
            padding-bottom: 4px;
        }}
        h3 {{
            font-size: 11pt;
            color: #011b44;
            margin-top: 18px;
            margin-bottom: 8px;
            font-weight: bold;
        }}
        p {{
            margin-bottom: 12px;
            text-align: justify;
        }}
        ul, ol {{
            margin-bottom: 12px;
            padding-left: 20px;
        }}
        li {{
            margin-bottom: 4px;
        }}
        code {{
            font-family: 'Courier New', 'Courier', monospace;
            background-color: #f7fafc;
            padding: 1px 3px;
            border-radius: 3px;
            font-size: 8.5pt;
        }}
        pre {{
            font-family: 'Courier New', 'Courier', monospace;
            background-color: #f7fafc;
            border: 1px solid #cbd5e0;
            padding: 8px;
            margin-bottom: 15px;
            display: block;
            font-size: 8pt;
            white-space: pre-wrap;
        }}
        pre code {{
            background-color: transparent;
            padding: 0;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
        }}
        th, td {{
            border: 1px solid #cbd5e0;
            padding: 6px 8px;
            text-align: left;
            font-size: 8.5pt;
        }}
        th {{
            background-color: #f7fafc;
            font-weight: bold;
            color: #011b44;
        }}
        tr:nth-child(even) {{
            background-color: #fcfcfc;
        }}
        hr {{
            border: 0;
            border-top: 1px solid #cbd5e0;
            margin: 20px 0;
        }}
    </style>
    </head>
    <body>
    <div id="footer">
        BusBoard Project Specification &nbsp;&nbsp;|&nbsp;&nbsp; Page <pdf:pagenumber>
    </div>
    {html_content}
    </body>
    </html>
    """
    
    print(f"Writing PDF to {pdf_file_path}...")
    with open(pdf_file_path, 'wb') as f:
        pisa_status = pisa.CreatePDF(styled_html, dest=f)
    
    return pisa_status.err

if __name__ == '__main__':
    err = convert_md_to_pdf('BusBoard_Full_Project_Spec.md', 'BusBoard_Full_Project_Spec.pdf')
    if not err:
        print("PDF generated successfully!")
        sys.exit(0)
    else:
        print(f"Error generating PDF: {err}")
        sys.exit(1)
