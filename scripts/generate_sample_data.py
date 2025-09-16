"""Script to generate synthetic sample data for testing and development."""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path
import uuid


def generate_capital_call_notice():
    """Generate a synthetic Capital Call Notice."""
    fund_ids = ["FUND-2024-001", "FUND-2024-002", "FUND-2024-003"]
    lp_ids = ["LP-001", "LP-002", "LP-003", "LP-004", "LP-005"]
    currencies = ["USD", "EUR", "GBP"]
    
    fund_id = random.choice(fund_ids)
    lp_id = random.choice(lp_ids)
    currency = random.choice(currencies)
    call_amount = round(random.uniform(100000, 5000000), 2)
    call_date = datetime.now() - timedelta(days=random.randint(1, 30))
    call_number = f"CC-{random.randint(1000, 9999)}"
    
    content = f"""
CAPITAL CALL NOTICE

Fund ID: {fund_id}
Limited Partner ID: {lp_id}
Call Number: {call_number}
Call Date: {call_date.strftime('%Y-%m-%d')}
Call Amount: {call_amount:,.2f} {currency}

Dear Limited Partner,

This notice serves to inform you of a capital call for your investment in {fund_id}.

Call Details:
- Call Amount: {call_amount:,.2f} {currency}
- Due Date: {(call_date + timedelta(days=30)).strftime('%Y-%m-%d')}
- Payment Method: Wire Transfer

Please remit payment by the due date to avoid any late fees.

Best regards,
Fund Management Team
"""
    
    return {
        "filename": f"capital_call_{fund_id}_{call_number}.pdf",
        "content": content,
        "document_type": "capital_call_notice",
        "extracted_data": {
            "fund_id": fund_id,
            "lp_id": lp_id,
            "call_number": call_number,
            "call_date": call_date.isoformat(),
            "call_amount": call_amount,
            "currency": currency
        }
    }


def generate_distribution_notice():
    """Generate a synthetic Distribution Notice."""
    fund_ids = ["FUND-2024-001", "FUND-2024-002", "FUND-2024-003"]
    lp_ids = ["LP-001", "LP-002", "LP-003", "LP-004", "LP-005"]
    currencies = ["USD", "EUR", "GBP"]
    distribution_types = ["ROC", "CI", "Dividend"]
    
    fund_id = random.choice(fund_ids)
    lp_id = random.choice(lp_ids)
    currency = random.choice(currencies)
    distribution_amount = round(random.uniform(50000, 2000000), 2)
    distribution_date = datetime.now() - timedelta(days=random.randint(1, 30))
    distribution_type = random.choice(distribution_types)
    
    content = f"""
DISTRIBUTION NOTICE

Fund ID: {fund_id}
Limited Partner ID: {lp_id}
Distribution Date: {distribution_date.strftime('%Y-%m-%d')}
Distribution Amount: {distribution_amount:,.2f} {currency}
Distribution Type: {distribution_type}

Dear Limited Partner,

We are pleased to announce a distribution from {fund_id}.

Distribution Details:
- Distribution Amount: {distribution_amount:,.2f} {currency}
- Distribution Type: {distribution_type}
- Payment Date: {distribution_date.strftime('%Y-%m-%d')}
- Payment Method: Wire Transfer

The distribution will be processed within 5 business days.

Best regards,
Fund Management Team
"""
    
    return {
        "filename": f"distribution_{fund_id}_{distribution_date.strftime('%Y%m%d')}.pdf",
        "content": content,
        "document_type": "distribution_notice",
        "extracted_data": {
            "fund_id": fund_id,
            "lp_id": lp_id,
            "distribution_date": distribution_date.isoformat(),
            "distribution_amount": distribution_amount,
            "distribution_type": distribution_type,
            "currency": currency
        }
    }


def generate_valuation_report():
    """Generate a synthetic Valuation Report."""
    methodologies = ["DCF", "Market Multiple", "Asset-Based", "Comparable Transactions"]
    discount_rates = [0.08, 0.10, 0.12, 0.15]
    
    methodology = random.choice(methodologies)
    discount_rate = random.choice(discount_rates)
    valuation_date = datetime.now() - timedelta(days=random.randint(1, 90))
    final_valuation = round(random.uniform(10000000, 100000000), 2)
    
    # Generate multiples
    multiples = {
        "revenue_multiple": round(random.uniform(5.0, 15.0), 1),
        "ebitda_multiple": round(random.uniform(8.0, 20.0), 1),
        "book_value_multiple": round(random.uniform(1.5, 4.0), 1)
    }
    
    content = f"""
VALUATION REPORT

Valuation Date: {valuation_date.strftime('%Y-%m-%d')}
Methodology: {methodology}
Discount Rate: {discount_rate:.1%}

Executive Summary:
This report presents the valuation of the portfolio company as of {valuation_date.strftime('%B %d, %Y')}.

Valuation Methodology:
The valuation was performed using the {methodology} approach with the following key assumptions:
- Discount Rate: {discount_rate:.1%}
- Terminal Growth Rate: 2.5%
- Market Risk Premium: 6.0%

Key Multiples:
- Revenue Multiple: {multiples['revenue_multiple']}x
- EBITDA Multiple: {multiples['ebitda_multiple']}x
- Book Value Multiple: {multiples['book_value_multiple']}x

Final Valuation: ${final_valuation:,.2f}

This valuation is based on the information available as of the valuation date and reflects our best estimate of fair value.

Prepared by:
Valuation Team
"""
    
    return {
        "filename": f"valuation_report_{valuation_date.strftime('%Y%m%d')}.pdf",
        "content": content,
        "document_type": "valuation_report",
        "extracted_data": {
            "valuation_date": valuation_date.isoformat(),
            "methodology": methodology,
            "discount_rate": discount_rate,
            "multiples": multiples,
            "final_valuation": final_valuation
        }
    }


def generate_quarterly_update():
    """Generate a synthetic Quarterly Update."""
    quarters = ["Q1", "Q2", "Q3", "Q4"]
    years = [2023, 2024]
    
    quarter = random.choice(quarters)
    year = random.choice(years)
    
    # Generate KPIs
    kpis = {
        "total_return": round(random.uniform(0.05, 0.25), 3),
        "irr": round(random.uniform(0.08, 0.20), 3),
        "dpi": round(random.uniform(0.8, 1.5), 2),
        "rvpi": round(random.uniform(0.6, 1.2), 2),
        "tvm": round(random.uniform(1.1, 1.8), 2)
    }
    
    highlights = [
        "Strong performance in technology sector investments",
        "Successful exit of portfolio company XYZ Corp",
        "New investment in promising AI startup",
        "Portfolio company ABC Inc. achieved profitability",
        "Strategic partnership with major industry player"
    ]
    
    selected_highlights = random.sample(highlights, random.randint(2, 4))
    
    content = f"""
QUARTERLY UPDATE - {quarter} {year}

Portfolio Performance Summary:
- Total Return: {kpis['total_return']:.1%}
- IRR: {kpis['irr']:.1%}
- DPI: {kpis['dpi']:.2f}x
- RVPI: {kpis['rvpi']:.2f}x
- TVM: {kpis['tvm']:.2f}x

Key Highlights:
{chr(10).join(f"- {highlight}" for highlight in selected_highlights)}

Market Outlook:
The {quarter} {year} period showed continued strength in our target sectors. Our portfolio companies demonstrated resilience and growth despite challenging market conditions.

Investment Activity:
- New Investments: {random.randint(1, 3)} companies
- Follow-on Investments: {random.randint(0, 2)} companies
- Exits: {random.randint(0, 2)} companies

Looking Ahead:
We remain optimistic about the opportunities in our target markets and continue to focus on value creation for our limited partners.

Best regards,
Investment Team
"""
    
    return {
        "filename": f"quarterly_update_{year}_{quarter}.pdf",
        "content": content,
        "document_type": "quarterly_update",
        "extracted_data": {
            "quarter": quarter,
            "year": year,
            "kpis": kpis,
            "narrative_highlights": selected_highlights
        }
    }


def generate_sample_documents(count=20):
    """Generate a set of sample documents."""
    documents = []
    
    # Generate different types of documents
    for i in range(count):
        doc_type = random.choice([
            "capital_call_notice",
            "distribution_notice", 
            "valuation_report",
            "quarterly_update"
        ])
        
        if doc_type == "capital_call_notice":
            doc = generate_capital_call_notice()
        elif doc_type == "distribution_notice":
            doc = generate_distribution_notice()
        elif doc_type == "valuation_report":
            doc = generate_valuation_report()
        elif doc_type == "quarterly_update":
            doc = generate_quarterly_update()
        
        # Add metadata
        doc["id"] = str(uuid.uuid4())
        doc["created_at"] = datetime.now().isoformat()
        doc["file_size"] = len(doc["content"])
        
        documents.append(doc)
    
    return documents


def save_sample_data(documents, output_file="sample_data.json"):
    """Save sample documents to a JSON file."""
    output_path = Path("data") / output_file
    output_path.parent.mkdir(exist_ok=True)
    
    with open(output_path, "w") as f:
        json.dump(documents, f, indent=2)
    
    print(f"Generated {len(documents)} sample documents saved to {output_path}")


if __name__ == "__main__":
    # Generate sample data
    print("Generating sample documents...")
    documents = generate_sample_documents(50)  # Generate 50 documents
    
    # Save to file
    save_sample_data(documents)
    
    # Print summary
    doc_types = {}
    for doc in documents:
        doc_type = doc["document_type"]
        doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
    
    print("\nDocument type distribution:")
    for doc_type, count in doc_types.items():
        print(f"  {doc_type}: {count}")
    
    print(f"\nTotal documents generated: {len(documents)}")
