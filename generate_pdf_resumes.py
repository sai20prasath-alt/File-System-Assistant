"""
generate_pdf_resumes.py - Generate dummy PDF resume files for sample_data.

Run this script to create PDF versions of resumes in the sample_data directory.
Requires the 'reportlab' package (installed via requirements.txt).

Usage:
    python generate_pdf_resumes.py

The generated PDF files will be placed in the sample_data/ directory.
"""

import os
import sys

def generate_pdf_resume(filepath: str, name: str, content_lines: list) -> None:
    """
    Generate a simple PDF resume file using reportlab.

    Args:
        filepath: Output path for the PDF file.
        name: Candidate name for the header.
        content_lines: List of text lines to include in the PDF.
    """
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.units import inch
        from reportlab.pdfgen import canvas
    except ImportError:
        print("reportlab is not installed. Creating text-based PDFs instead.")
        _create_simple_pdf(filepath, name, content_lines)
        return

    c = canvas.Canvas(filepath, pagesize=letter)
    width, height = letter

    # Title
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(width / 2, height - 1 * inch, f"RESUME - {name}")

    # Content
    c.setFont("Helvetica", 10)
    y_position = height - 1.5 * inch
    line_height = 14

    for line in content_lines:
        if y_position < 1 * inch:
            c.showPage()
            c.setFont("Helvetica", 10)
            y_position = height - 1 * inch

        # Bold section headers
        if line.isupper() and len(line.strip()) > 2:
            c.setFont("Helvetica-Bold", 12)
            y_position -= 8  # Extra spacing before headers
            c.drawString(1 * inch, y_position, line)
            c.setFont("Helvetica", 10)
        else:
            c.drawString(1 * inch, y_position, line)

        y_position -= line_height

    c.save()
    print(f"Created PDF: {filepath}")


def _create_simple_pdf(filepath: str, name: str, content_lines: list) -> None:
    """
    Create a minimal valid PDF file without reportlab.

    This produces a basic but valid PDF that can be read by PyPDF2.
    Used as a fallback when reportlab is not available.

    Args:
        filepath: Output path for the PDF file.
        name: Candidate name for the content.
        content_lines: Text lines to embed.
    """
    full_text = f"RESUME - {name}\n\n" + "\n".join(content_lines)
    # Escape special PDF characters
    full_text = full_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    # Build a minimal but valid PDF
    pdf_content = f"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj

2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj

3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]
   /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>
endobj

4 0 obj
<< /Length {len(full_text) + 50} >>
stream
BT
/F1 10 Tf
40 750 Td
({full_text}) Tj
ET
endstream
endobj

5 0 obj
<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>
endobj

xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000266 00000 n 
trailer
<< /Size 6 /Root 1 0 R >>
startxref
0
%%EOF
"""

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(pdf_content)
    print(f"Created simple PDF: {filepath}")


def main():
    """Generate sample PDF resumes."""
    sample_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_data")
    os.makedirs(sample_dir, exist_ok=True)

    # Resume 1: Raj Patel - Cloud Architect (Senior)
    raj_lines = [
        "CONTACT INFORMATION",
        "Name: Raj Patel",
        "Email: raj.patel@email.com",
        "Phone: (555) 890-1234",
        "Location: Atlanta, GA",
        "",
        "PROFESSIONAL SUMMARY",
        "Cloud Solutions Architect with 10+ years in enterprise IT and",
        "5 years specializing in cloud architecture. Expert in AWS and Azure",
        "multi-cloud strategies. Led cloud migrations for Fortune 500 companies.",
        "Strong background in Python automation and infrastructure as code.",
        "",
        "TECHNICAL SKILLS",
        "Cloud: AWS (all major services), Azure, GCP",
        "IaC: Terraform, CloudFormation, ARM Templates, Pulumi",
        "Languages: Python, Go, PowerShell, Bash, Java",
        "Containers: Docker, Kubernetes, ECS, AKS",
        "Networking: VPC, Transit Gateway, Direct Connect, ExpressRoute",
        "Security: IAM, KMS, WAF, Security Hub, Azure Sentinel",
        "Databases: Aurora, DynamoDB, CosmosDB, Redshift",
        "",
        "PROFESSIONAL EXPERIENCE",
        "",
        "Principal Cloud Architect | CloudPeak Consulting, Atlanta, GA",
        "January 2021 - Present",
        "- Designed multi-cloud architecture for a global bank processing",
        "  $50B+ in daily transactions across AWS and Azure.",
        "- Led cloud migration of 300+ on-premise applications to AWS,",
        "  completing 6 months ahead of schedule.",
        "- Reduced cloud spend by 40% through FinOps practices and",
        "  automated resource optimization using Python scripts.",
        "- Established cloud center of excellence (CCoE) and trained",
        "  50+ engineers across 8 teams.",
        "",
        "Senior Cloud Engineer | TechForward Inc., Charlotte, NC",
        "March 2018 - December 2020",
        "- Implemented disaster recovery strategy with RPO < 15min and",
        "  RTO < 1hr using AWS multi-region architecture.",
        "- Built automated compliance checking using AWS Config Rules",
        "  and custom Python Lambda functions.",
        "- Designed serverless data processing pipeline using AWS Lambda,",
        "  Step Functions, and DynamoDB.",
        "",
        "Systems Engineer | DataCenter Solutions, Raleigh, NC",
        "June 2014 - February 2018",
        "- Managed enterprise virtualization using VMware vSphere.",
        "- Initiated cloud adoption strategy and POC with AWS.",
        "- Automated server provisioning with Ansible and Python.",
        "",
        "EDUCATION",
        "Master of Science in Information Systems",
        "Georgia Institute of Technology, Atlanta, GA",
        "Graduated: December 2013",
        "",
        "Bachelor of Engineering in Computer Engineering",
        "University of Mumbai, India",
        "Graduated: May 2011",
        "",
        "CERTIFICATIONS",
        "- AWS Solutions Architect - Professional",
        "- Azure Solutions Architect Expert",
        "- Google Cloud Professional Cloud Architect",
        "- TOGAF 9.2 Certified",
    ]
    generate_pdf_resume(
        os.path.join(sample_dir, "resume_raj_patel.pdf"),
        "RAJ PATEL",
        raj_lines,
    )

    # Resume 2: Lisa Kim - Mobile Developer (Mid)
    lisa_lines = [
        "CONTACT INFORMATION",
        "Name: Lisa Kim",
        "Email: lisa.kim@email.com",
        "Phone: (555) 901-2345",
        "Location: Los Angeles, CA",
        "",
        "PROFESSIONAL SUMMARY",
        "Mobile Developer with 4 years of experience building native and",
        "cross-platform mobile applications. Proficient in Swift, Kotlin,",
        "and React Native. Delivered apps with 1M+ downloads on both",
        "App Store and Google Play.",
        "",
        "TECHNICAL SKILLS",
        "Mobile: Swift, SwiftUI, Kotlin, Jetpack Compose, React Native",
        "Languages: JavaScript, TypeScript, Python, Dart (Flutter)",
        "Backend: Node.js, Firebase, GraphQL, REST APIs",
        "Databases: SQLite, Realm, Core Data, Firestore",
        "Tools: Xcode, Android Studio, Fastlane, CocoaPods, Gradle",
        "CI/CD: GitHub Actions, Bitrise, App Center",
        "Design: Figma, Sketch, Adobe XD",
        "",
        "PROFESSIONAL EXPERIENCE",
        "",
        "Mobile Developer | AppWorks Studio, Los Angeles, CA",
        "July 2022 - Present",
        "- Lead iOS development for a fitness tracking app with 500K+",
        "  active users using Swift and SwiftUI.",
        "- Implemented real-time workout tracking with HealthKit integration",
        "  and background location services.",
        "- Built cross-platform features using React Native for rapid",
        "  iteration on both iOS and Android.",
        "- Reduced app crash rate from 2.1% to 0.3% through systematic",
        "  bug fixing and crash reporting analysis.",
        "",
        "Junior Mobile Developer | StartApp Innovations, San Diego, CA",
        "January 2021 - June 2022",
        "- Developed Android features for an e-commerce app using Kotlin",
        "  and Jetpack Compose.",
        "- Built reusable UI component library shared across 3 apps.",
        "- Implemented push notifications and deep linking functionality.",
        "- Wrote unit and UI tests using XCTest and Espresso.",
        "",
        "EDUCATION",
        "Bachelor of Science in Computer Science",
        "UCLA, Los Angeles, CA",
        "Graduated: June 2020 | GPA: 3.6/4.0",
        "",
        "PROJECTS",
        "- MealPlanner: iOS app for weekly meal planning with grocery list",
        "  generation (10K+ downloads, 4.7 star rating)",
        "- CityGuide: React Native travel companion app with offline maps",
    ]
    generate_pdf_resume(
        os.path.join(sample_dir, "resume_lisa_kim.pdf"),
        "LISA KIM",
        lisa_lines,
    )

    print("\nPDF resume generation complete!")


if __name__ == "__main__":
    main()
