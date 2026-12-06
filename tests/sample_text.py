"""Generates realistic-looking study sentences for testing."""
TOPICS = ["photosynthesis", "respiration", "digestion", "circulation", "evaporation", "condensation",
          "magnetism", "friction", "gravitation", "electricity", "reflection", "refraction",
          "fermentation", "pollination", "germination", "excretion", "combustion", "corrosion"]
FACTS = ["is an important natural process that scientists study carefully in many laboratories",
         "depends on temperature, pressure and the materials that are present in the environment",
         "was first described clearly by early researchers who observed repeated patterns in nature",
         "can be demonstrated in the classroom with simple equipment and careful measurement",
         "plays a significant role in the daily lives of plants, animals and human communities"]


def make_sentences(n):
    return [f"{TOPICS[i % len(TOPICS)].capitalize()} {FACTS[(i * 7 + i // 5) % len(FACTS)]} in example number {i}."
            for i in range(n)]
