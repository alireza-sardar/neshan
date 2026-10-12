"""Registration contract for built-in and future agency implementations."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from importlib import import_module


@dataclass(frozen=True)
class CommandSpec:
    description: str
    entrypoint: str
    prefix_args: tuple[str, ...] = ()

    def run(self, argv: list[str]):
        """Invoke a synchronous main(argv) without altering process sys.argv."""
        module, function = self.entrypoint.split(":", 1)
        return getattr(import_module(module), function)([*self.prefix_args, *argv])


@dataclass(frozen=True)
class AgencySpec:
    slug: str
    name: str
    origin: str
    commands: Mapping[str, CommandSpec] = field(default_factory=dict)
    crawler_factory: str | None = None
    name_fa: str | None = None
    tours_enabled: bool = False
    search_adapter: str | None = None
    display_order: int = 1000

    def __post_init__(self):
        if self.tours_enabled and (not self.name_fa or not self.search_adapter):
            raise ValueError('Tours-enabled agency needs name_fa and search_adapter')
