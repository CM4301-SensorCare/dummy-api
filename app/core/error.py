class DecodeError(Exception):
    """Invalidly formatted packets or problems with type decoding."""
    pass

class ProtocolError(Exception):
    """Issues outside of malformed packets, i.e, a version mismatch or sending packets out of the expected order."""
    pass

class ValidationError(Exception):
    """Used for configs - if a config doesn't match the schema when saving / loading, an error is raised."""
    pass

class UnintendedLogicError(Exception):
    """There may be a built-in way to do it but idk it. If a logic goes down a path where it should've ruled it out, use this."""

class UnsupportedTypeError(Exception):
    """If a type doesn't have a registered serializer, this is a problem."""

    def __init__(self, data_type, details = None):
        context = "" if details is None else ": " + details
        super().__init__(f"Attempted to use sensor with unregistered type '{data_type}'{context}")