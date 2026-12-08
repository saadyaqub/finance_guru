import pandas as pd
import pytest
 
from app.data_extraction.raw_data_extractor import (
    parse_accounting_cell,
    detect_sheet_currency_and_period,
    extract_pairs,
    extract_pairs_from_file,
)
 
# parse_accounting_cell returns (balance_type, currency, value).
# Dr/Cr cells keep a positive value and put the side in balance_type.
# Parentheses and minus signs give a negative value with no balance_type.
 
 
@pytest.mark.parametrize(
    "cell, expected",
    [
        # Cells pandas already read as numbers
        pytest.param(500.0, (None, None, 500.0), id="plain-float"),
        pytest.param(500, (None, None, 500.0), id="plain-int"),
        pytest.param(-500.0, (None, None, -500.0), id="plain-negative-float"),
        # Dr/Cr suffixes
        pytest.param("233.00Dr.", ("Dr", None, 233.0), id="dr-suffix"),
        pytest.param("84,111.52Cr.", ("Cr", None, 84111.52), id="cr-suffix"),
        pytest.param("233.00 Debit", ("Dr", None, 233.0), id="debit-word"),
        pytest.param("84111.52 Credit", ("Cr", None, 84111.52), id="credit-word"),
        pytest.param("233.00 dr", ("Dr", None, 233.0), id="lowercase-dr"),
        pytest.param("233.00 CR", ("Cr", None, 233.0), id="uppercase-cr"),
        pytest.param(
            "1,234,567.89Dr.", ("Dr", None, 1234567.89), id="thousands-separators"
        ),
        # Messy whitespace seen in real exports
        pytest.param(
            "353,625.45Dr     ", ("Dr", None, 353625.45), id="trailing-whitespace"
        ),
        pytest.param("1,000\xa0Dr", ("Dr", None, 1000.0), id="non-breaking-space"),
        # Explicit negatives
        pytest.param("(233.00)", (None, None, -233.0), id="parentheses"),
        pytest.param("(1,204.50)", (None, None, -1204.5), id="parentheses-commas"),
        pytest.param("-233.00", (None, None, -233.0), id="minus-sign"),
        # Number as text with no marker
        pytest.param("353625.45", (None, None, 353625.45), id="bare-number-text"),
        # Currency markers
        pytest.param("$1,000", (None, "$", 1000.0), id="dollar-symbol"),
        pytest.param("SAR 1,000.50", (None, "SAR", 1000.5), id="iso-code"),
        pytest.param("(€10,000)", (None, "€", -10000.0), id="currency-in-parentheses"),
        pytest.param("-$5,000", (None, "$", -5000.0), id="minus-with-currency"),
        pytest.param("$1,000Dr.", ("Dr", "$", 1000.0), id="currency-with-dr"),
    ],
)
def test_parse_accounting_cell_valid_values(cell, expected):
    result = parse_accounting_cell(cell=cell)
    assert result == expected
 
 
@pytest.mark.parametrize(
    "cell",
    [
        pytest.param("---", id="triple-dash"),
        pytest.param("-", id="single-dash"),
        pytest.param("", id="empty-string"),
        pytest.param("   ", id="whitespace-only"),
        pytest.param("N/A", id="na"),
        pytest.param("Cash in Hand", id="label-text"),
        pytest.param("$", id="currency-symbol-only"),
        pytest.param(None, id="none"),
        pytest.param(float("nan"), id="nan"),
        pytest.param(pd.Timestamp("2017-10-11"), id="timestamp"),
    ],
)
def test_parse_accounting_cell_non_values_return_none(cell):
    result = parse_accounting_cell(cell=cell)
    assert result == (None, None, None)
 
 
# detect_sheet_currency_and_period
 
 
@pytest.mark.parametrize(
    "header, expected_currency",
    [
        pytest.param("currency: SAR", "SAR", id="iso-code"),
        pytest.param("Currency: USD", "USD", id="iso-code-usd"),
        pytest.param("Amounts in $", "$", id="dollar-symbol"),
        pytest.param("Amounts in €", "€", id="euro-symbol"),
        pytest.param("Income Statement", None, id="no-currency"),
        # "all" and "pen" are ISO codes (ALL, PEN) but are ordinary words here
        pytest.param("All figures in thousands", None, id="ignores-lowercase-all"),
        pytest.param("open pen", None, id="ignores-lowercase-pen"),
        # Known limitation: ALL is an ISO code (Albanian lek), so an all-caps
        # header is read as a currency. Remove the mark if the extractor changes.
        pytest.param(
            "ALL FIGURES IN THOUSANDS",
            None,
            id="ignores-uppercase-all",
            marks=pytest.mark.xfail(strict=True, reason="ALL read as a currency code"),
        ),
    ],
)
def test_detect_currency(header, expected_currency):
    df = pd.DataFrame([["Example Co", None], [header, None]])
    currency, period = detect_sheet_currency_and_period(df=df)
    assert currency == expected_currency
 
 
@pytest.mark.parametrize(
    "header, expected_period",
    [
        pytest.param("From : 01-Sep-2017    To: 30-Sep-2017", "2017", id="date-range"),
        pytest.param("FY2024", "FY2024", id="fiscal-year"),
        pytest.param("Q1 2024", "Q1 2024", id="quarter"),
        pytest.param("December 31, 2024", "December 31, 2024", id="full-date"),
        pytest.param("12/31/2024", "12/31/2024", id="slash-date"),
        pytest.param(2024.0, "2024", id="year-stored-as-float"),
        pytest.param("Income Statement", None, id="no-period"),
    ],
)
def test_detect_period(header, expected_period):
    df = pd.DataFrame([["Example Co", None], [header, None]])
    currency, period = detect_sheet_currency_and_period(df=df)
    assert period == expected_period
 
 
def test_detect_period_first_match_wins():
    df = pd.DataFrame([["FY2024", None], ["FY2023", None]])
    currency, period = detect_sheet_currency_and_period(df=df)
    assert period == "FY2024"
 
 
@pytest.mark.parametrize(
    "max_rows, expected",
    [
        pytest.param(10, (None, None), id="default-window-misses-row-11"),
        pytest.param(15, ("SAR", "FY2024"), id="wider-window-finds-row-11"),
    ],
)
def test_detect_only_scans_the_top_rows(max_rows, expected):
    rows = [["filler", None] for _ in range(10)]
    rows.append(["currency: SAR FY2024", None])  # the 11th row
    df = pd.DataFrame(rows)
 
    result = detect_sheet_currency_and_period(df=df, max_rows=max_rows)
    assert result == expected
 
 
# extract_pairs
 
 
@pytest.mark.parametrize(
    "rows",
    [
        pytest.param([["Gross Profit Items:", None, None]], id="heading-without-value"),
        pytest.param([["Sales Returns", None, "---"]], id="placeholder-value"),
        pytest.param([[None, 500.0, None]], id="number-without-label"),
        pytest.param([[None, None, None]], id="blank-row"),
    ],
)
def test_extract_pairs_skips_rows_without_a_label_and_value(rows):
    results = extract_pairs(df=pd.DataFrame(rows))
    assert results == []
 
 
def test_extract_pairs_normal_case():
    df = pd.DataFrame(
        [
            ["Income Statement", None, None],
            ["Net Sales", None, "84,111.52Cr."],
            [None, None, None],
        ]
    )
    results = extract_pairs(df=df)
 
    assert len(results) == 1
    assert results[0].label == "Net Sales"
    assert results[0].value == 84111.52
    assert results[0].balance_type == "Cr"
 
 
def test_extract_pairs_label_and_value_in_distant_columns():
    df = pd.DataFrame([["Gross Profit", None, None, None, "34462.07"]])
    results = extract_pairs(df=df)
 
    assert len(results) == 1
    assert results[0].label == "Gross Profit"
    assert results[0].value == 34462.07
    assert results[0].label_column == "Col_1"
    assert results[0].value_column == "Col_5"
 
 
def test_extract_pairs_stops_at_first_value_in_row():
    df = pd.DataFrame([["Net Sales", "84,111.52Cr.", "80,000.00Cr."]])
    results = extract_pairs(df=df)
 
    assert len(results) == 1
    assert results[0].value == 84111.52
 
 
def test_extract_pairs_ignores_text_between_label_and_value():
    df = pd.DataFrame([["CGS", "see note 3", "49,629.45Dr."]])
    results = extract_pairs(df=df)
 
    assert len(results) == 1
    assert results[0].value == 49629.45
    assert results[0].balance_type == "Dr"
 
 
def test_extract_pairs_integer_cell():
    df = pd.DataFrame([["Cash in Hand", 500]])
    results = extract_pairs(df=df)
    assert results[0].value == 500.0
 
 
def test_extract_pairs_cleans_label_whitespace():
    df = pd.DataFrame([["  Net Sales\xa0", 100.0], ["Rent\u200b", 50.0]])
    results = extract_pairs(df=df)
    assert [r.label for r in results] == ["Net Sales", "Rent"]
 
 
def test_extract_pairs_empty_dataframe():
    results = extract_pairs(df=pd.DataFrame())
    assert results == []
 
 
def test_extract_pairs_records_audit_metadata():
    df = pd.DataFrame(
        [
            [None, "Heading", None],
            [None, "Net Sales", "84,111.52Cr."],
        ]
    )
    results = extract_pairs(df=df, source_file="jan.xlsx", source_sheet="Income")
 
    assert results[0].row_index == 2  # 1-based, matches the Excel row number
    assert results[0].label_column == "Col_2"
    assert results[0].value_column == "Col_3"
    assert results[0].source_file == "jan.xlsx"
    assert results[0].source_sheet == "Income"
 
 
def test_extract_pairs_applies_sheet_currency_and_period_to_every_item():
    df = pd.DataFrame(
        [
            ["currency: SAR", None],
            ["From : 01-Sep-2017    To: 30-Sep-2017", None],
            ["Net Sales", "84,111.52Cr."],
            ["CGS", "49,629.45Dr."],
        ]
    )
    results = extract_pairs(df=df)
 
    assert len(results) == 2
    assert [r.currency for r in results] == ["SAR", "SAR"]
    assert [r.period for r in results] == ["2017", "2017"]
 
 
def test_extract_pairs_cell_currency_overrides_sheet_currency():
    df = pd.DataFrame(
        [
            ["currency: SAR", None],
            ["Net Sales", "84,111.52Cr."],
            ["Cash", "$500"],
        ]
    )
    results = extract_pairs(df=df)
 
    assert [r.currency for r in results] == ["SAR", "$"]
 
 
def test_extract_pairs_realistic_income_statement_layout():
    # Labels in one column, values far to the right, title block above,
    # headings and placeholder rows mixed in (mirrors a real export).
    df = pd.DataFrame(
        [
            [None, None, None, None, None, None, None, None, None, None],
            [
                None,
                None,
                None,
                None,
                None,
                "Example Trading Co.",
                None,
                None,
                None,
                None,
            ],
            [None, None, None, None, None, "Income Statement", None, None, None, None],
            [None, None, None, None, None, "currency: SAR", None, None, None, None],
            [
                None,
                None,
                None,
                None,
                None,
                "From : 01-Sep-2017    To: 30-Sep-2017",
                None,
                None,
                None,
                None,
            ],
            [None, None, None, None, None, None, None, None, None, None],
            [None, None, "Revenue", None, None, None, None, None, None, None],
            [
                None,
                None,
                "Net Sales",
                None,
                None,
                None,
                None,
                None,
                None,
                "84,111.52Cr.",
            ],
            [None, None, "Sales Returns", None, None, None, None, None, None, "---"],
            [
                None,
                None,
                "Sales Discount",
                None,
                None,
                None,
                None,
                None,
                None,
                "233.00Dr.",
            ],
            [
                None,
                None,
                "Direct Expense",
                None,
                None,
                None,
                None,
                None,
                None,
                "49,649.45Dr.",
            ],
            [None, None, None, None, None, None, None, None, None, None],
            [None, None, None, None, None, None, None, "Gross Profit", None, 34462.07],
        ]
    )
    results = extract_pairs(df=df)
 
    assert [r.label for r in results] == [
        "Net Sales",
        "Sales Discount",
        "Direct Expense",
        "Gross Profit",
    ]
    assert [r.value for r in results] == [84111.52, 233.0, 49649.45, 34462.07]
    assert [r.balance_type for r in results] == ["Cr", "Dr", "Dr", None]
    assert results[0].currency == "SAR"
    assert results[0].period == "2017"
 
 
# extract_pairs_from_file
 
 
@pytest.fixture
def two_sheet_workbook(tmp_path):
    path = tmp_path / "statement.xlsx"
    income = pd.DataFrame([["Net Sales", "84,111.52Cr."], ["Gross Profit", 34462.07]])
    balance = pd.DataFrame([["Cash", "12,037.00Dr."]])
    with pd.ExcelWriter(path) as writer:
        income.to_excel(writer, sheet_name="Income", header=False, index=False)
        balance.to_excel(writer, sheet_name="Balance", header=False, index=False)
    return str(path)
 
 
@pytest.mark.parametrize(
    "sheet_name, expected_labels, expected_sheet",
    [
        pytest.param(None, ["Net Sales", "Gross Profit"], "Income", id="first-sheet"),
        pytest.param("Balance", ["Cash"], "Balance", id="named-sheet"),
    ],
)
def test_extract_pairs_from_file_sheet_selection(
    two_sheet_workbook, sheet_name, expected_labels, expected_sheet
):
    results = extract_pairs_from_file(
        file_path=two_sheet_workbook, sheet_name=sheet_name
    )
 
    assert [r.label for r in results] == expected_labels
    assert results[0].source_sheet == expected_sheet
    assert results[0].source_file == "statement.xlsx"
 