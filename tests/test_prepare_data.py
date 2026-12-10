"""Check public extract conversion with synthetic, schema-shaped records."""
import csv
import io
from datetime import date
from zipfile import ZipFile

import pytest

from scripts.prepare_data import DRUGS, REACTIONS, REPORTS, prepare
from canada_vigilance.data_loader import load_datasets
from canada_vigilance.validation import validate_datasets
from canada_vigilance.summaries import summarize_products


def _encode(columns, records):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, delimiter='$', quoting=csv.QUOTE_ALL)
    for record in records:
        writer.writerow([record.get(key, '') for key in columns])
    return stream.getvalue()


def _archive(path, malformed=False, duplicate=False):
    report = {
        'REPORT_ID': '001', 'REPORT_NO': '000012345',
        'DATINTRECEIVED': '2024-01-02', 'DATRECEIVED': '03-JAN-2024',
        'GENDER_ENG': 'Female', 'AGE_Y': '45', 'SERIOUSNESS_ENG': 'Yes',
    }
    reports = [report, dict(report, REPORT_ID='002', DATINTRECEIVED='2023-12-31'),
               dict(report, REPORT_ID='003', DATINTRECEIVED='')]
    if duplicate:
        reports.append(report)
    drugs = [dict(REPORT_DRUG_ID='D1', REPORT_ID='001', DRUG_PRODUCT_ID='0007', DRUGNAME='TEST $ PRODUCT', DRUGINVOLV_ENG='Suspect'),
             dict(REPORT_DRUG_ID='D2', REPORT_ID='002', DRUG_PRODUCT_ID='0008', DRUGNAME='OTHER', DRUGINVOLV_ENG='Concomitant')]
    reactions = [dict(REACTION_ID='X1', REPORT_ID='001', PT_NAME_ENG='Example', SOC_NAME_ENG='Example class')]
    with ZipFile(path, 'w') as archive:
        archive.writestr('extract/Reports.txt', _encode(REPORTS, reports))
        archive.writestr('extract/Report_Drug.txt', 'broken\n' if malformed else _encode(DRUGS, drugs))
        archive.writestr('extract/Reactions.txt', _encode(REACTIONS, reactions))
    return path


def test_public_extract_conversion(tmp_path):
    archive = _archive(tmp_path / 'synthetic.zip')
    dest = tmp_path / 'prepared'
    provenance = prepare(archive, dest, date(2024, 1, 1), date(2025, 12, 31))
    assert provenance['counts'] == {'reports': 1, 'report_drugs': 1, 'reactions': 1}
    assert provenance['source_reports_without_initial_receipt_date'] == 1
    assert len(provenance['sha256']) == 64
    data = load_datasets(dest)
    assert validate_datasets(data)['valid']
    assert data['reports']['REPORT_NO'].iloc[0] == '000012345'
    assert data['reports']['DATINTRECEIVED'].iloc[0] == '02-JAN-24'
    assert data['reports']['SERIOUSNESS_ENG'].iloc[0] == 'Serious'
    result = summarize_products(data['report_drugs']).iloc[0]
    assert result['DRUG_PRODUCT_ID'] == '0007'
    assert result['DRUGNAME'] == 'TEST $ PRODUCT'
    assert result['REPORT_COUNT'] == 1
    with pytest.raises(FileExistsError):
        prepare(archive, dest, date(2024, 1, 1), date(2025, 12, 31))


@pytest.mark.parametrize('options', [{'malformed': True}, {'duplicate': True}])
def test_invalid_extract_leaves_no_partial_data(tmp_path, options):
    archive = _archive(tmp_path / 'invalid.zip', **options)
    dest = tmp_path / 'prepared'
    with pytest.raises(ValueError):
        prepare(archive, dest, date(2024, 1, 1), date(2025, 12, 31))
    assert not list(dest.glob('*.csv'))



def test_public_extract_recovers_unescaped_interior_quotes(tmp_path):
    original = _archive(tmp_path / 'original.zip')
    archive = tmp_path / 'unescaped.zip'
    with ZipFile(original) as src, ZipFile(archive, 'w') as dst:
        for name in src.namelist():
            content = src.read(name)
            if name.endswith('Report_Drug.txt'):
                content = content.replace(b'TEST $ PRODUCT', b'TEST "ABC" $ PRODUCT')
            dst.writestr(name, content)
    dest = tmp_path / 'prepared'
    provenance = prepare(archive, dest, date(2024, 1, 1), date(2025, 12, 31))
    assert provenance['recovered_quoted_records'] == {'Report_Drug.txt': 1}
    assert provenance['counts'] == {'reports': 1, 'report_drugs': 1, 'reactions': 1}
    data = load_datasets(dest)
    assert validate_datasets(data)['valid']
    assert data['report_drugs']['DRUGNAME'].iloc[0] == 'TEST "ABC" $ PRODUCT'


def test_unrecoverable_quote_error_does_not_publish_partial_files(tmp_path):
    original = _archive(tmp_path / 'original.zip')
    archive = tmp_path / 'unrecoverable.zip'
    with ZipFile(original) as src, ZipFile(archive, 'w') as dst:
        for name in src.namelist():
            content = src.read(name)
            if name.endswith('Report_Drug.txt'):
                content = b'"D1"$"bad "quote" remaining"\n'
            dst.writestr(name, content)
    dest = tmp_path / 'prepared'
    with pytest.raises(ValueError, match='Report_Drug.txt, physical line 1'):
        prepare(archive, dest, date(2024, 1, 1), date(2025, 12, 31))
    assert not list(dest.glob('*.csv'))
