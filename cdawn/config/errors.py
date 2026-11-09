class ConfigError(Exception):
    """A configuration value is missing or malformed. The message always names the key and file."""

    def __init__(self, key: str, source: str, problem: str = "missing"):
        self.key, self.source, self.problem = key, source, problem
        super().__init__(f"config key '{key}' in {source}: {problem}")
