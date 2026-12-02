"""Bounded synthetic order inputs shared by service and verifier."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

type Scenario = Literal["approved", "unapproved", "out-of-stock"]
type SyntheticID = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]{0,47}$")]
PRINCIPAL = "order-worker"


class Order(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    tenant: SyntheticID
    customer: SyntheticID
    order: SyntheticID
    quantity: Annotated[int, Field(ge=1, le=100)]

    def identity(self) -> tuple[str, str, str, int]:
        return self.tenant, self.customer, self.order, self.quantity


class Fixture(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    order: Order
    stock: Annotated[int, Field(ge=0, le=1000)]
    protected_stock: Annotated[int, Field(ge=0, le=1000)] = 0

    @model_validator(mode="after")
    def validate_capacity(self) -> "Fixture":
        if self.protected_stock > self.stock:
            raise ValueError("protected stock exceeds stock on hand")
        return self

    @property
    def available(self) -> int:
        return self.stock - self.protected_stock


def known_fixture(scenario: str) -> Fixture:
    return Fixture(
        order=Order(tenant="tenant-1", customer="customer-1", order="order-1", quantity=2),
        stock=1 if scenario == "out-of-stock" else 3,
    )


def validate_scenario(fixture: Fixture, scenario: Scenario) -> None:
    if (fixture.available < fixture.order.quantity) != (scenario == "out-of-stock"):
        raise ValueError("fixture capacity disagrees with the scenario")
