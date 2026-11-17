"""Seed real knowledge base and build GraphRAG for sales roles."""
import os
import sys
import psycopg2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from core.graph_rag import build_graph, stats, top_entities
except ImportError:
    from backend.core.graph_rag import build_graph, stats, top_entities

DSN = os.getenv("DATABASE_URL", "postgresql://aicall_app:aicall_app@db:5432/aicall")

KB_SALES_1 = """# AICall Real Estate Knowledge Base

## Overview
AICall Realty is a premier luxury real estate advisory in Bangalore and Mumbai. We represent premium gated communities, high-rise luxury apartments, and boutique villas.

## Projects and Locations
- Villa Nova: Located in Whitefield, Bangalore. 3 BHK and 4 BHK luxury villas ranging from 2800 to 4200 sq ft carpet area. Starting at 2.4 Crores INR. Handover in December 2026.
- Azure Towers: Located in Indiranagar, Bangalore. 2 BHK and 3 BHK skyline residences ranging from 1450 to 2100 sq ft. Starting at 1.8 Crores INR. Immediate possession.
- Ocean Crest: Located in Worli, Mumbai. 3 BHK, 4 BHK, and 5 BHK penthouses with Arabian Sea views. Starting at 7.5 Crores INR. Ready to move.

## Pricing and Payment Plans
- 10:80:10 Construction Linked Payment Plan available across all under-construction projects.
- Special festive discount of 5% on base sales price for bookings completed within 14 days of site visit.
- Covered car parking included with 3 BHK and above configurations.
- Club membership, legal charges, and GST are extra at actuals.

## Amenities and Highlights
- 40000 sq ft clubhouse with temperature-controlled infinity swimming pool.
- Full-sized badminton courts, squash courts, and rooftop tennis court.
- 24/7 biometric security, EV charging stations at every dedicated parking slot.
- 80% open landscaped green spaces designed by international landscape architects.

## Site Visit Process
- Site visits can be scheduled Monday through Sunday between 10:00 AM and 6:00 PM.
- Complimentary chauffeur-driven pickup and drop arranged from your residence or office.
- Dedicated senior sales consultant Priya Sharma or Rajesh Nair will guide you through the model apartment.
- To book a site visit, confirm your preferred date and time with our agent.
"""

def main():
    conn = psycopg2.connect(DSN)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT id FROM tenants LIMIT 1")
    trow = cur.fetchone()
    tenant_id = trow[0] if trow else "ten_bc1098d18cba"
    cur.execute("SELECT set_config('app.tenant_id', %s, false)", (tenant_id,))
    cur.execute("UPDATE role_state SET rag = %s WHERE role = 'sales_1'", (KB_SALES_1,))
    print(f"Updated role_state for sales_1: {cur.rowcount} rows (tenant: {tenant_id})")
    conn.close()

    res = build_graph("sales_1", KB_SALES_1)
    print("Graph build result:", res)
    st = stats("sales_1")
    print("Graph stats:", st)
    top = top_entities("sales_1", limit=10)
    print("Top entities:", top)

if __name__ == "__main__":
    main()
