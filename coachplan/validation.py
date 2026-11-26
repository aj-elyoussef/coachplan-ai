"""Validate user input before it reaches the model."""

LEVELS = ("beginner", "intermediate", "advanced")
MIN_MINUTES, MAX_MINUTES = 15, 120
# field name -> (maximum length, required)
TEXT_FIELDS = {
    "activity": (80, True),
    "goal": (200, True),
    "equipment": (200, False),
    "notes": (400, False),
}


class ValidationError(ValueError):
    """Raised with a message that is safe to show the user."""


def validate_request(data):
    if not isinstance(data, dict):
        raise ValidationError("Send the request as a JSON object.")

    clean = {}
    for name, (limit, required) in TEXT_FIELDS.items():
        value = data.get(name, "")
        if not isinstance(value, str):
            raise ValidationError(f"'{name}' must be text.")
        value = value.strip()
        if required and not value:
            raise ValidationError(f"Please enter a value for '{name}'.")
        if len(value) > limit:
            raise ValidationError(f"'{name}' must be {limit} characters or fewer.")
        clean[name] = value

    level = data.get("level")
    if level not in LEVELS:
        raise ValidationError(f"'level' must be one of: {', '.join(LEVELS)}.")
    clean["level"] = level

    minutes = data.get("duration")
    # bool is a subclass of int, so rule it out explicitly
    if (not isinstance(minutes, int) or isinstance(minutes, bool)
            or not MIN_MINUTES <= minutes <= MAX_MINUTES):
        raise ValidationError(
            f"'duration' must be a whole number from {MIN_MINUTES} to {MAX_MINUTES}."
        )
    clean["duration"] = minutes
    return clean
