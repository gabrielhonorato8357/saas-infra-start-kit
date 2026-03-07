"""Tenant service — create tenant and hydrate plans/meters from config."""

from datetime import date, timedelta

from config.meter_loader import load_meters
from config.plan_loader import load_plans
from models.api_key import APIKey
from models.customer import Customer
from models.meter import Meter, MeterType
from models.plan import Plan, PricingModel
from models.tenant import Tenant
from models.usage_event import UsageEvent
from models.wallet import Wallet



def _billing_cycle_for_wallet() -> tuple[date, date]:
    """Return current billing cycle (month) boundaries."""
    today = date.today()
    start = today.replace(day=1)
    # First day of next month minus one day = last day of current month
    if today.month == 12:
        next_first = today.replace(year=today.year + 1, month=1, day=1)
    else:
        next_first = today.replace(month=today.month + 1, day=1)
    end = next_first - timedelta(days=1)
    return start, end


async def create_tenant(name: str, slug: str) -> Tenant:
    """Create tenant and hydrate plans + meters from YAML config."""
    tenant = Tenant(name=name, slug=slug)
    await tenant.insert()

    # Hydrate plans from config
    for plan_data in load_plans():
        plan = Plan(
            tenant_id=tenant.id,
            name=plan_data["name"],
            pricing_model=PricingModel(plan_data["pricing_model"]),
            provider=plan_data.get("provider"),
            pricing_config=plan_data.get("meters", plan_data.get("pricing_config", {})),
            entitlements=plan_data.get("entitlements", {}),
            free_tier=plan_data.get("free_tier"),
        )
        await plan.insert()

    # Hydrate meters from config
    for meter_data in load_meters():
        meter = Meter(
            tenant_id=tenant.id,
            name=meter_data["name"],
            type=MeterType(meter_data["type"]),
            unit=meter_data["unit"],
        )
        await meter.insert()

    return tenant


async def get_tenant(tenant_id: str) -> Tenant | None:
    """Get tenant by id."""
    return await Tenant.find_one(Tenant.id == tenant_id)


async def list_tenants_for_context(tenant_id: str | None, is_operator: bool = False) -> list[Tenant]:
    """List tenants visible to context. Operator sees all; tenant-scoped returns single tenant."""
    if is_operator:
        return await Tenant.find().to_list()
    if not tenant_id:
        return []
    tenant = await Tenant.find_one(Tenant.id == tenant_id)
    return [tenant] if tenant else []


async def update_tenant(tenant_id: str, **kwargs) -> Tenant | None:
    """Update tenant. Only name and slug allowed."""
    tenant = await Tenant.find_one(Tenant.id == tenant_id)
    if not tenant:
        return None
    if "name" in kwargs:
        tenant.name = kwargs["name"]
    if "slug" in kwargs:
        tenant.slug = kwargs["slug"]
    await tenant.save()
    return tenant


async def delete_tenant(tenant_id: str) -> bool:
    """Delete tenant and cascade to customers, wallets, plans, meters, api_keys, usage_events."""
    tenant = await Tenant.find_one(Tenant.id == tenant_id)
    if not tenant:
        return False

    # Cascade: customers -> wallets; also usage_events, plans, meters, api_keys
    customers = await Customer.find(Customer.tenant_id == tenant_id).to_list()
    for c in customers:
        await Wallet.find(Wallet.customer_id == c.id).delete()
    await Customer.find(Customer.tenant_id == tenant_id).delete()
    await UsageEvent.find(UsageEvent.tenant_id == tenant_id).delete()
    await Plan.find(Plan.tenant_id == tenant_id).delete()
    await Meter.find(Meter.tenant_id == tenant_id).delete()
    await APIKey.find(APIKey.tenant_id == tenant_id).delete()
    await tenant.delete()
    return True


async def create_customer(
    tenant_id: str,
    external_id: str,
    plan_id: str,
    name: str | None = None,
    email: str | None = None,
) -> Customer:
    """Create customer under tenant with wallet. Validates plan exists."""
    plan = await Plan.find_one(Plan.id == plan_id, Plan.tenant_id == tenant_id)
    if not plan:
        return None

    customer = Customer(
        tenant_id=tenant_id,
        plan_id=plan_id,
        external_id=external_id,
        name=name,
        email=email,
    )
    await customer.insert()

    cycle_start, cycle_end = _billing_cycle_for_wallet()
    wallet = Wallet(
        customer_id=customer.id,
        billing_cycle_start=cycle_start,
        billing_cycle_end=cycle_end,
    )
    await wallet.insert()

    return customer


async def get_customer(tenant_id: str, customer_id: str) -> Customer | None:
    """Get customer by id (tenant-scoped)."""
    return await Customer.find_one(
        Customer.id == customer_id,
        Customer.tenant_id == tenant_id,
    )


async def list_customers(tenant_id: str) -> list[Customer]:
    """List customers for tenant."""
    return await Customer.find(Customer.tenant_id == tenant_id).to_list()


async def update_customer(
    tenant_id: str,
    customer_id: str,
    **kwargs,
) -> Customer | None:
    """Update customer (tenant-scoped)."""
    customer = await get_customer(tenant_id, customer_id)
    if not customer:
        return None
    if "external_id" in kwargs:
        customer.external_id = kwargs["external_id"]
    if "plan_id" in kwargs:
        # Validate plan exists for tenant
        plan = await Plan.find_one(
            Plan.id == kwargs["plan_id"],
            Plan.tenant_id == tenant_id,
        )
        if not plan:
            return None
        customer.plan_id = kwargs["plan_id"]
    if "name" in kwargs:
        customer.name = kwargs["name"]
    if "email" in kwargs:
        customer.email = kwargs["email"]
    await customer.save()
    return customer


async def sync_meters_to_tenants(meters_data: list[dict]) -> None:
    """Sync meter configs to all tenants. Adds new meters; updates existing by name."""
    tenants = await Tenant.find().to_list()
    for meter_data in meters_data:
        name = meter_data.get("name")
        if not name:
            continue
        meter_type = MeterType(meter_data.get("type", "custom"))
        unit = meter_data.get("unit", "units")
        for tenant in tenants:
            existing = await Meter.find_one(
                Meter.tenant_id == tenant.id,
                Meter.name == name,
            )
            if existing:
                existing.type = meter_type
                existing.unit = unit
                await existing.save()
            else:
                meter = Meter(
                    tenant_id=tenant.id,
                    name=name,
                    type=meter_type,
                    unit=unit,
                )
                await meter.insert()


async def sync_plans_to_tenants(plan_id: str, plan_data: dict) -> None:
    """Sync a plan config to all tenants. Updates existing plans by name, adds new ones."""
    plan_name = plan_data.get("name", plan_id)
    pricing_model = PricingModel(plan_data["pricing_model"])
    provider = plan_data.get("provider")
    pricing_config = plan_data.get("meters") or plan_data.get("pricing_config") or {}
    entitlements = plan_data.get("entitlements") or {}
    free_tier = plan_data.get("free_tier")

    tenants = await Tenant.find().to_list()
    for tenant in tenants:
        existing = await Plan.find_one(
            Plan.tenant_id == tenant.id,
            Plan.name == plan_name,
        )
        if existing:
            existing.pricing_model = pricing_model
            existing.provider = provider
            existing.pricing_config = pricing_config
            existing.entitlements = entitlements
            existing.free_tier = free_tier
            await existing.save()
        else:
            plan = Plan(
                tenant_id=tenant.id,
                name=plan_name,
                pricing_model=pricing_model,
                provider=provider,
                pricing_config=pricing_config,
                entitlements=entitlements,
                free_tier=free_tier,
            )
            await plan.insert()


async def delete_customer(tenant_id: str, customer_id: str) -> bool:
    """Delete customer and wallet (tenant-scoped)."""
    customer = await get_customer(tenant_id, customer_id)
    if not customer:
        return False
    await Wallet.find(Wallet.customer_id == customer_id).delete()
    await UsageEvent.find(UsageEvent.customer_id == customer_id).delete()
    await customer.delete()
    return True
