import pytest

from app.tools.ratio_calculator import (
    current_ratio,
    quick_ratio,
    cash_ratio,
    working_capital,
    debt_to_equity_ratio,
    debt_to_asset_ratio,
    interest_coverage_ratio,
    equity_multiplier,
    return_on_assets,
    return_on_equity,
    net_profit_margin,
    gross_profit_margin,
    operating_margin,
    inventory_turnover,
    inventory_turnover_closing_only,
    receivables_turnover,
    receivables_turnover_closing_only,
    days_sales_outstanding,
    asset_turnover,
)

# Normal cases: (function, inputs, expected value worked out by hand)


@pytest.mark.parametrize(
    "func, kwargs, expected",
    [
        # Liquidity
        pytest.param(
            current_ratio,
            dict(current_assets=500000, current_liabilities=100000),
            5.0,
            id="current_ratio",
        ),
        pytest.param(
            current_ratio,
            dict(current_assets=0, current_liabilities=100000),
            0.0,
            id="current_ratio-zero-assets-is-valid",
        ),
        pytest.param(
            quick_ratio,
            dict(current_assets=200000, inventory=100000, current_liabilities=50000),
            2.0,
            id="quick_ratio",
        ),
        pytest.param(
            cash_ratio,
            dict(cash_and_cash_equivalents=50000, current_liabilities=25000),
            2.0,
            id="cash_ratio",
        ),
        pytest.param(
            working_capital,
            dict(current_assets=200000, current_liabilities=100000),
            100000,
            id="working_capital",
        ),
        pytest.param(
            working_capital,
            dict(current_assets=100000, current_liabilities=150000),
            -50000,
            id="working_capital-negative-is-valid",
        ),
        # Leverage and solvency
        pytest.param(
            debt_to_equity_ratio,
            dict(total_liabilities=400000, total_equity=200000),
            2.0,
            id="debt_to_equity_ratio",
        ),
        pytest.param(
            debt_to_asset_ratio,
            dict(total_liabilities=300000, total_assets=1000000),
            0.3,
            id="debt_to_asset_ratio",
        ),
        pytest.param(
            interest_coverage_ratio,
            dict(ebit=100000, interest_expenses=20000),
            5.0,
            id="interest_coverage_ratio",
        ),
        pytest.param(
            equity_multiplier,
            dict(total_equity=200000, total_assets=1000000),
            5.0,
            id="equity_multiplier",
        ),
        # Profitability
        pytest.param(
            return_on_assets,
            dict(net_income=50000, total_assets=500000),
            0.1,
            id="return_on_assets",
        ),
        pytest.param(
            return_on_equity,
            dict(net_income=50000, total_equity=250000),
            0.2,
            id="return_on_equity",
        ),
        pytest.param(
            net_profit_margin,
            dict(net_income=40000, total_revenue=400000),
            0.1,
            id="net_profit_margin",
        ),
        pytest.param(
            net_profit_margin,
            dict(net_income=-40000, total_revenue=400000),
            -0.1,
            id="net_profit_margin-net-loss-is-valid",
        ),
        pytest.param(
            gross_profit_margin,
            dict(total_revenue=500000, cogs=300000),
            0.4,
            id="gross_profit_margin",
        ),
        pytest.param(
            operating_margin,
            dict(operating_income=60000, total_revenue=400000),
            0.15,
            id="operating_margin",
        ),
        # Efficiency
        pytest.param(
            inventory_turnover,
            dict(cogs=300000, opening_inventory=40000, closing_inventory=60000),
            6.0,  # average inventory = (40000 + 60000) / 2 = 50000
            id="inventory_turnover",
        ),
        pytest.param(
            inventory_turnover,
            dict(cogs=300000, opening_inventory=0, closing_inventory=60000),
            10.0,  # only the AVERAGE must be non-zero: (0 + 60000) / 2 = 30000
            id="inventory_turnover-zero-opening-is-valid",
        ),
        pytest.param(
            inventory_turnover_closing_only,
            dict(cogs=300000, closing_inventory=50000),
            6.0,
            id="inventory_turnover_closing_only",
        ),
        pytest.param(
            receivables_turnover,
            dict(
                revenue=480000,
                opening_accounts_receivable=30000,
                closing_accounts_receivable=50000,
            ),
            12.0,  # average AR = (30000 + 50000) / 2 = 40000
            id="receivables_turnover",
        ),
        pytest.param(
            receivables_turnover_closing_only,
            dict(revenue=480000, closing_accounts_receivable=40000),
            12.0,
            id="receivables_turnover_closing_only",
        ),
        pytest.param(
            days_sales_outstanding,
            dict(receivables_turnover_value=10),
            36.5,  # 365 / 10
            id="days_sales_outstanding",
        ),
        pytest.param(
            asset_turnover,
            dict(revenue=800000, total_assets=400000),
            2.0,
            id="asset_turnover",
        ),
    ],
)
def test_ratio_normal_cases(func, kwargs, expected):
    result = func(**kwargs)
    assert result == pytest.approx(expected)


# Invalid inputs: (function, inputs, fragment of the expected error message)
# Matching the message confirms the RIGHT check fired, not just any ValueError.


@pytest.mark.parametrize(
    "func, kwargs, message",
    [
        # Liquidity
        pytest.param(
            current_ratio,
            dict(current_assets=200000, current_liabilities=0),
            "Current liabilities",
            id="current_ratio-zero-liabilities",
        ),
        pytest.param(
            quick_ratio,
            dict(current_assets=20000, inventory=10000, current_liabilities=0),
            "Current liabilities",
            id="quick_ratio-zero-liabilities",
        ),
        pytest.param(
            quick_ratio,
            dict(current_assets=20000, inventory=-10000, current_liabilities=50000),
            "Inventory value cannot be negative",
            id="quick_ratio-negative-inventory",
        ),
        pytest.param(
            quick_ratio,
            dict(current_assets=20000, inventory=50000, current_liabilities=10000),
            "greater than current assets",
            id="quick_ratio-inventory-exceeds-current-assets",
        ),
        pytest.param(
            cash_ratio,
            dict(cash_and_cash_equivalents=50000, current_liabilities=0),
            "Current liabilities",
            id="cash_ratio-zero-liabilities",
        ),
        # Leverage and solvency
        pytest.param(
            debt_to_equity_ratio,
            dict(total_liabilities=400000, total_equity=0),
            "Total equity",
            id="debt_to_equity_ratio-zero-equity",
        ),
        pytest.param(
            debt_to_asset_ratio,
            dict(total_liabilities=300000, total_assets=0),
            "Total assets",
            id="debt_to_asset_ratio-zero-assets",
        ),
        pytest.param(
            debt_to_asset_ratio,
            dict(total_liabilities=300000, total_assets=-1),
            "Total assets",
            id="debt_to_asset_ratio-negative-assets",
        ),
        pytest.param(
            interest_coverage_ratio,
            dict(ebit=100000, interest_expenses=0),
            "Interest expenses",
            id="interest_coverage_ratio-zero-interest",
        ),
        pytest.param(
            equity_multiplier,
            dict(total_equity=200000, total_assets=0),
            "Total assets",
            id="equity_multiplier-zero-assets",
        ),
        # equity_multiplier divides by total_equity, so zero EQUITY is the real
        # division-by-zero risk. This case fails until the function validates it.
        pytest.param(
            equity_multiplier,
            dict(total_equity=0, total_assets=1000000),
            "Total equity",
            id="equity_multiplier-zero-equity",
        ),
        # Profitability
        pytest.param(
            return_on_assets,
            dict(net_income=50000, total_assets=0),
            "Total assets",
            id="return_on_assets-zero-assets",
        ),
        pytest.param(
            return_on_equity,
            dict(net_income=50000, total_equity=0),
            "Total equity",
            id="return_on_equity-zero-equity",
        ),
        pytest.param(
            net_profit_margin,
            dict(net_income=40000, total_revenue=0),
            "Total revenue",
            id="net_profit_margin-zero-revenue",
        ),
        pytest.param(
            gross_profit_margin,
            dict(total_revenue=0, cogs=300000),
            "Total revenue",
            id="gross_profit_margin-zero-revenue",
        ),
        pytest.param(
            gross_profit_margin,
            dict(total_revenue=-1, cogs=300000),
            "Total revenue",
            id="gross_profit_margin-negative-revenue",
        ),
        pytest.param(
            operating_margin,
            dict(operating_income=60000, total_revenue=0),
            "Total revenue",
            id="operating_margin-zero-revenue",
        ),
        pytest.param(
            operating_margin,
            dict(operating_income=60000, total_revenue=-1),
            "Total revenue",
            id="operating_margin-negative-revenue",
        ),
        # Efficiency
        pytest.param(
            inventory_turnover,
            dict(cogs=300000, opening_inventory=-1, closing_inventory=60000),
            "cannot be negative",
            id="inventory_turnover-negative-opening",
        ),
        pytest.param(
            inventory_turnover,
            dict(cogs=300000, opening_inventory=40000, closing_inventory=-1),
            "cannot be negative",
            id="inventory_turnover-negative-closing",
        ),
        pytest.param(
            inventory_turnover,
            dict(cogs=300000, opening_inventory=0, closing_inventory=0),
            "Average inventory",
            id="inventory_turnover-zero-average",
        ),
        pytest.param(
            inventory_turnover_closing_only,
            dict(cogs=300000, closing_inventory=0),
            "Closing inventory",
            id="inventory_turnover_closing_only-zero",
        ),
        pytest.param(
            inventory_turnover_closing_only,
            dict(cogs=300000, closing_inventory=-100),
            "Closing inventory",
            id="inventory_turnover_closing_only-negative",
        ),
        pytest.param(
            receivables_turnover,
            dict(
                revenue=480000,
                opening_accounts_receivable=-1,
                closing_accounts_receivable=50000,
            ),
            "cannot be negative",
            id="receivables_turnover-negative-opening",
        ),
        pytest.param(
            receivables_turnover,
            dict(
                revenue=480000,
                opening_accounts_receivable=30000,
                closing_accounts_receivable=-1,
            ),
            "cannot be negative",
            id="receivables_turnover-negative-closing",
        ),
        pytest.param(
            receivables_turnover,
            dict(
                revenue=480000,
                opening_accounts_receivable=0,
                closing_accounts_receivable=0,
            ),
            "Average accounts receivable",
            id="receivables_turnover-zero-average",
        ),
        pytest.param(
            receivables_turnover_closing_only,
            dict(revenue=480000, closing_accounts_receivable=0),
            "Closing accounts receivable",
            id="receivables_turnover_closing_only-zero",
        ),
        pytest.param(
            receivables_turnover_closing_only,
            dict(revenue=480000, closing_accounts_receivable=-100),
            "Closing accounts receivable",
            id="receivables_turnover_closing_only-negative",
        ),
        pytest.param(
            days_sales_outstanding,
            dict(receivables_turnover_value=0),
            "Receivables turnover value",
            id="days_sales_outstanding-zero",
        ),
        pytest.param(
            days_sales_outstanding,
            dict(receivables_turnover_value=-5),
            "Receivables turnover value",
            id="days_sales_outstanding-negative",
        ),
        pytest.param(
            asset_turnover,
            dict(revenue=800000, total_assets=0),
            "Total assets",
            id="asset_turnover-zero-assets",
        ),
        pytest.param(
            asset_turnover,
            dict(revenue=800000, total_assets=-100),
            "Total assets",
            id="asset_turnover-negative-assets",
        ),
    ],
)
def test_ratio_invalid_inputs_raise(func, kwargs, message):
    with pytest.raises(ValueError, match=message):
        func(**kwargs)


# Behaviour that does not fit a table


def test_days_sales_outstanding_chains_from_receivables_turnover():
    turnover = receivables_turnover(
        revenue=365000,
        opening_accounts_receivable=10000,
        closing_accounts_receivable=10000,
    )  # 365000 / 10000 = 36.5
    result = days_sales_outstanding(receivables_turnover_value=turnover)
    assert result == pytest.approx(10.0)