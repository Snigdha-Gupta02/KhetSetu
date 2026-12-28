"""What the agent must tell the assistant for each kind of entry, in English and Hindi."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EntryFormat:
    """The opening words of a message, and what the rest of it must contain."""

    context: str
    needs_en: str
    example_en: str
    needs_hi: str
    example_hi: str

    def opening(self, farmer_name: str) -> str:
        """Return the words put in front of the message, naming the farmer."""
        return self.context.format(farmer=farmer_name)

    def guide(self) -> str:
        """Return the checklist shown above the message box."""
        return (
            f"**Tell me:** {self.needs_en}  \n*Example:* {self.example_en}\n\n"
            f"**बताइए:** {self.needs_hi}  \n*उदाहरण:* {self.example_hi}"
        )


ENTRY_FORMATS: dict[str, EntryFormat] = {
    "Expense": EntryFormat(
        context="Expense for farmer {farmer}:",
        needs_en=(
            "field name, category (seed, fertiliser, pesticide, labour, machinery, "
            "irrigation or other), item, quantity (optional), amount in ₹, date"
        ),
        example_en="North Field, fertiliser, urea 50 kg, 1350, today",
        needs_hi=(
            "खेत का नाम, श्रेणी (बीज, खाद, कीटनाशक, मज़दूरी, मशीन, सिंचाई या अन्य), "
            "सामान, मात्रा (वैकल्पिक), रकम ₹ में, तारीख"
        ),
        example_hi="उत्तर खेत, खाद, यूरिया 50 किलो, 1350, आज",
    ),
    "Field": EntryFormat(
        context="New field for farmer {farmer}:",
        needs_en=(
            "field name, area in acres, soil (sandy, loamy, clay, silt, black, red, alluvial), "
            "irrigation (rainfed, canal, borewell, well, tank, drip)"
        ),
        example_en="East Plot, 2.5 acres, clay soil, well",
        needs_hi=(
            "खेत का नाम, क्षेत्रफल एकड़ में, मिट्टी (बलुई, दोमट, चिकनी, काली, लाल, जलोढ़), "
            "सिंचाई (वर्षा, नहर, बोरवेल, कुआँ, तालाब, ड्रिप)"
        ),
        example_hi="पूर्वी खेत, 2.5 एकड़, चिकनी मिट्टी, कुआँ",
    ),
    "Crop cycle": EntryFormat(
        context="Crop cycle for farmer {farmer}:",
        needs_en=(
            "field name, crop, season (kharif, rabi or zaid), year, sowing date, area in acres"
        ),
        example_en="North Field, wheat, rabi 2026, sown on 10 November, 1.5 acres",
        needs_hi=("खेत का नाम, फसल, मौसम (खरीफ, रबी या जायद), साल, बुवाई की तारीख, क्षेत्रफल एकड़ में"),
        example_hi="उत्तर खेत, गेहूं, रबी 2026, 10 नवंबर को बुवाई, 1.5 एकड़",
    ),
    "Balance sheet": EntryFormat(
        context="Balance sheet question for farmer {farmer}:",
        needs_en=(
            "what you want to know (summary, best crop or worst crop); season and year are optional"
        ),
        example_en="How much profit this season?",
        needs_hi=("आप क्या जानना चाहते हैं (सारांश, सबसे अच्छी या सबसे खराब फसल); मौसम और साल वैकल्पिक हैं"),
        example_hi="इस मौसम में कितना मुनाफा हुआ?",
    ),
}
