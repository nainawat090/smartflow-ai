LEVELS = {
    "LOW": ("#22c55e", "Traffic is flowing freely", "Keep normal signal timing."),
    "MEDIUM": ("#facc15", "Moderate traffic", "Monitor the road and allow a longer green."),
    "HIGH": ("#ef4444", "Heavy traffic", "Give priority green time and consider diversions."),
}

def density(count, low_max=8, medium_max=20):
    return "LOW" if count <= low_max else "MEDIUM" if count <= medium_max else "HIGH"
