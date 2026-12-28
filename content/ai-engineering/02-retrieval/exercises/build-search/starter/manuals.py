"""Made-up excerpts from Spoke's workshop manuals, and questions to test search with."""

CHUNKS = [
    {
        "id": "metro-e3/cockpit",
        "text": "Metro E3 cockpit. Stem faceplate bolts torque 5 Nm. Tighten in a cross pattern.",
    },
    {
        "id": "metro-e3/brakes",
        "text": "Metro E3 brakes. Hydraulic disc with resin pads. Caliper mount bolts torque 7 Nm.",
    },
    {
        "id": "trailhawk/cockpit",
        "text": "Trailhawk cockpit. Stem faceplate bolts torque 8 Nm. Tighten in a cross pattern.",
    },
    {
        "id": "trailhawk/wheels",
        "text": "Trailhawk wheels. Thru axle torque 12 Nm. Grease the threads before fitting.",
    },
    {
        "id": "gravel-gx/drivetrain",
        "text": "Gravel GX drivetrain. Replace the chain when the wear gauge reads 0.5 percent.",
    },
    {
        "id": "shop/safety",
        "text": "Workshop safety. Disconnect the battery of an electric bike before any work "
        "on the motor, the wiring or the brakes, and store it away from the bench.",
    },
]

CASES = [
    {"question": "Metro E3 stem faceplate torque", "relevant": ["metro-e3/cockpit"]},
    {"question": "Which pads does the Metro E3 use?", "relevant": ["metro-e3/brakes"]},
    {
        "question": "When should a Gravel GX chain be replaced?",
        "relevant": ["gravel-gx/drivetrain"],
    },
    {
        "question": "Working on the brakes of a Metro E3 electric bike",
        "relevant": ["metro-e3/brakes", "shop/safety"],
    },
    {"question": "handlebar clamp screws on the E3", "relevant": ["metro-e3/cockpit"]},
]
