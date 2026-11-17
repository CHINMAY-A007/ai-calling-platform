"""Test suite for RAG chunking, GraphRAG entity extraction, edge building, and API endpoints."""

import sys
import unittest
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from rag import (
    _split_heading_sections,
    _split_long_section,
    _chunk_text,
    get_rag_store,
    index_role_rag,
    query_role_chunks,
    rag_context_for_role,
    role_chunk_count,
)
from core.graph_rag import (
    extract_entities,
    build_graph,
    stats,
    top_entities,
    search,
)


SAMPLE_KB = """# AICall Real Estate Knowledge Base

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


class TestRagChunking(unittest.TestCase):
    def test_heading_aware_chunking(self):
        sections = _split_heading_sections(SAMPLE_KB)
        self.assertGreaterEqual(len(sections), 5)
        self.assertTrue(any("Villa Nova" in s for s in sections))
        self.assertTrue(any("Pricing and Payment Plans" in s for s in sections))

    def test_chunk_text(self):
        chunks = _chunk_text(SAMPLE_KB, chunk_chars=900, overlap_chars=180)
        self.assertGreaterEqual(len(chunks), 4)
        for c in chunks:
            self.assertTrue(len(c) <= 1200)

    def test_empty_chunking(self):
        self.assertEqual(_chunk_text(""), [])
        self.assertEqual(_chunk_text("   "), [])


class TestGraphRagEntityExtraction(unittest.TestCase):
    def test_entity_extraction_quality(self):
        entities = extract_entities(SAMPLE_KB)
        self.assertIn("villa nova", entities)
        self.assertIn("azure towers", entities)
        self.assertIn("ocean crest", entities)
        self.assertIn("bangalore", entities)
        self.assertIn("mumbai", entities)
        self.assertIn("whitefield", entities)
        self.assertIn("indiranagar", entities)
        self.assertIn("worli", entities)
        self.assertIn("priya sharma", entities)
        self.assertIn("rajesh nair", entities)

    def test_measure_extraction(self):
        entities = extract_entities(SAMPLE_KB)
        self.assertIn("2.4 crores", entities)
        self.assertIn("1.8 crores", entities)
        self.assertIn("7.5 crores", entities)
        self.assertIn("3 bhk", entities)
        self.assertIn("4200 sq ft", entities)
        self.assertIn("5%", entities)

    def test_no_trailing_periods_or_sentence_bleed(self):
        entities = extract_entities(SAMPLE_KB)
        for e in entities:
            self.assertFalse(e.endswith("."))
            self.assertNotIn(".\n", e)
            self.assertNotIn(". ", e)

    def test_empty_extraction(self):
        self.assertEqual(extract_entities(""), [])
        self.assertEqual(extract_entities("   "), [])


class TestGraphRagBuildingAndSearch(unittest.TestCase):
    ROLE = "test_graphrag_role"

    @classmethod
    def setUpClass(cls):
        build_graph(cls.ROLE, SAMPLE_KB)

    def test_stats(self):
        st = stats(self.ROLE)
        self.assertEqual(st["role"], self.ROLE)
        self.assertGreater(st["chunks"], 0)
        self.assertGreater(st["entities"], 20)
        self.assertGreater(st["edges"], 50)
        self.assertTrue(st["has_graph"])

    def test_top_entities(self):
        top = top_entities(self.ROLE, limit=10)
        self.assertGreater(len(top), 0)
        names = [item["name"] for item in top]
        self.assertTrue(any(n in names for n in ["bangalore", "bhk", "villa nova", "pricing", "3 bhk"]))

    def test_hybrid_search_with_entities(self):
        results = search(self.ROLE, "villa nova whitefield 3 bhk", top_k=6)
        self.assertGreater(len(results), 0)
        top = results[0]
        self.assertIn("text", top)
        self.assertIn("score", top)
        self.assertIn("entities", top)
        self.assertIn("Villa Nova", top["text"])
        self.assertGreater(top["score"], 0)
        self.assertTrue(len(top["entities"]) > 0)

    def test_graph_hop_retrieval(self):
        # Querying about Arabian Sea should connect to Ocean Crest in Worli, Mumbai
        results = search(self.ROLE, "Arabian Sea penthouses", top_k=6)
        self.assertGreater(len(results), 0)
        self.assertIn("Ocean Crest", results[0]["text"])

    def test_rag_context_formatting(self):
        ctx = rag_context_for_role(self.ROLE, "payment plans and discounts")
        self.assertIn("Pricing and Payment Plans", ctx)
        self.assertIn("discount", ctx.lower())


if __name__ == "__main__":
    unittest.main()
