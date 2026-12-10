"""Convert the public Health Canada flat-file ZIP to analysis-ready CSVs.

Source layout: https://www.canada.ca/en/health-canada/services/drugs-health-products/medeffect-canada/adverse-reaction-database/canada-vigilance-adverse-reaction-online-database-data-structures.html

Only the fields used by the analytics application are retained. Raw files
are never published by this project. The parser fails on schema-width changes.
"""
import argparse
import csv
import hashlib
import io
import json
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

REPORTS = (
    'REPORT_ID REPORT_NO VERSION_NO DATRECEIVED DATINTRECEIVED MAH_NO '
    'REPORT_TYPE_CODE REPORT_TYPE_ENG REPORT_TYPE_FR GENDER_CODE GENDER_ENG '
    'GENDER_FR AGE AGE_Y AGE_UNIT_ENG AGE_UNIT_FR OUTCOME_CODE OUTCOME_ENG '
    'OUTCOME_FR WEIGHT WEIGHT_UNIT_ENG WEIGHT_UNIT_FR HEIGHT HEIGHT_UNIT_ENG '
    'HEIGHT_UNIT_FR SERIOUSNESS_CODE SERIOUSNESS_ENG SERIOUSNESS_FR DEATH '
    'DISABILITY CONGENITAL_ANOMALY LIFE_THREATENING HOSP_REQUIRED '
    'OTHER_MEDICALLY_IMP_COND REPORTER_TYPE_ENG REPORTER_TYPE_FR SOURCE_CODE '
    'SOURCE_ENG SOURCE_FR E2B_IMP_SAFETYREPORT_ID AUTHORITY_NUMB COMPANY_NUMB'
).split()
DRUGS = (
    'REPORT_DRUG_ID REPORT_ID DRUG_PRODUCT_ID DRUGNAME DRUGINVOLV_ENG '
    'DRUGINVOLV_FR ROUTEADMIN_ENG ROUTEADMIN_FR UNIT_DOSE_QTY DOSE_UNIT_ENG '
    'DOSE_UNIT_FR FREQUENCY FREQ_TIME FREQUENCY_TIME_ENG FREQUENCY_TIME_FR '
    'FREQ_TIME_UNIT_ENG FREQ_TIME_UNIT_FR THERAPY_DURATION '
    'THERAPY_DURATION_UNIT_ENG THERAPY_DURATION_UNIT_FR DOSAGEFORM_ENG DOSAGEFORM_FR'
).split()
REACTIONS = (
    'REACTION_ID REPORT_ID DURATION DURATION_UNIT_ENG DURATION_UNIT_FR '
    'PT_NAME_ENG PT_NAME_FR SOC_NAME_ENG SOC_NAME_FR MEDDRA_VERSION'
).split()
REPORT_FIELDS = (
    'REPORT_ID REPORT_NO DATRECEIVED DATINTRECEIVED REPORT_TYPE_ENG GENDER_ENG '
    'AGE AGE_Y AGE_UNIT_ENG OUTCOME_ENG SERIOUSNESS_ENG DEATH DISABILITY '
    'CONGENITAL_ANOMALY LIFE_THREATENING HOSP_REQUIRED OTHER_MEDICALLY_IMP_COND '
    'REPORTER_TYPE_ENG SOURCE_ENG'
).split()
DRUG_FIELDS = 'REPORT_DRUG_ID REPORT_ID DRUG_PRODUCT_ID DRUGNAME DRUGINVOLV_ENG'.split()
REACTION_FIELDS = 'REACTION_ID REPORT_ID PT_NAME_ENG SOC_NAME_ENG'.split()


def _recover_quoted_record(lines, width):
    """Recover single-line records with unescaped interior quotes.

    Prefer explicit quote-dollar-quote boundaries. A fallback using raw
    dollar separators is allowed only if the width and field wrappers agree.
    Never guess a column position or skip an invalid record.
    """
    if len(lines) != 1:
        return None
    row = lines[0].rstrip('\r\n')
    if row.startswith('"') and row.endswith('"'):
        fields = row[1:-1].split('"$"')
        if len(fields) == width:
            return fields
    fields = row.split('$')
    if len(fields) != width:
        return None
    values = []
    for field in fields:
        if len(field) >= 2 and field.startswith('"') and field.endswith('"'):
            values.append(field[1:-1])
        elif '"' not in field:
            values.append(field)
        else:
            return None
    return values


def read_rows(archive, filename, columns, encoding, recovered=None):
    matches = [n for n in archive.namelist() if Path(n).name.casefold() == filename.casefold()]
    if len(matches) != 1:
        raise ValueError(f'Expected exactly one {filename}; found {len(matches)}')
    with archive.open(matches[0]) as raw, io.TextIOWrapper(raw, encoding=encoding, newline='') as text:
        lines = []

        def tracked_lines():
            for physical_line in text:
                lines.append(physical_line)
                yield physical_line

        reader = csv.reader(tracked_lines(), delimiter='$', quotechar='"', strict=True)
        while True:
            lines.clear()
            first_line = reader.line_num + 1
            try:
                values = next(reader)
            except StopIteration:
                break
            except csv.Error as exc:
                values = _recover_quoted_record(lines, len(columns))
                if values is None:
                    raise ValueError(f'{filename}, physical line {first_line}: cannot recover malformed quoted record ({exc})') from exc
                if recovered is not None:
                    recovered[filename] = recovered.get(filename, 0) + 1
            if not values or not any(v.strip() for v in values):
                continue
            if first_line == 1 and [v.strip().upper() for v in values] == columns:
                continue
            if len(values) != len(columns):
                raise ValueError(f'{filename}, record at physical line {first_line}: expected {len(columns)} fields, got {len(values)}; verify source layout')
            yield dict(zip(columns, (v.strip() for v in values)))


def parse_date(value):
    if not value:
        return None
    for fmt in ('%d-%b-%y', '%d-%b-%Y', '%Y-%m-%d', '%Y-%m-%d %H:%M:%S', '%d-%b-%Y %H:%M:%S'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise ValueError(f'Unsupported nonempty date format: {value!r}')


def normalized_date(value):
    parsed = parse_date(value)
    return parsed.strftime('%d-%b-%y').upper() if parsed else ''


def prepare(source, output, start, end, encoding='utf-8-sig'):
    if start > end or start.year < 1969 or end.year > 2068:
        raise ValueError('Choose an ordered date range between 1969 and 2068 (dashboard uses two-digit years).')
    output.mkdir(parents=True, exist_ok=True)
    names = ('reports.csv', 'report_drugs.csv', 'reactions.csv', 'provenance.json')
    if any((output / n).exists() for n in names):
        raise FileExistsError('Output already contains data. Choose a fresh directory or move existing files first.')
    counts = {}
    recovered = {}
    ids = set()
    missing_date = 0
    # Write to a staging directory so malformed extracts do not leave partial CSVs.
    with TemporaryDirectory(dir=output) as staging, ZipFile(source) as archive:
        temp = Path(staging)
        with (temp / names[0]).open('w', encoding='utf-8', newline='') as out:
            writer = csv.DictWriter(out, REPORT_FIELDS, extrasaction='ignore')
            writer.writeheader()
            for row in read_rows(archive, 'Reports.txt', REPORTS, encoding, recovered):
                received = parse_date(row['DATINTRECEIVED'])
                if received is None:
                    missing_date += 1
                    continue
                if not start <= received <= end:
                    continue
                key = row['REPORT_ID']
                if not key or key in ids:
                    raise ValueError('Missing or duplicate selected REPORT_ID; review source.')
                ids.add(key)
                row['DATINTRECEIVED'] = normalized_date(row['DATINTRECEIVED'])
                row['DATRECEIVED'] = normalized_date(row['DATRECEIVED'])
                # Official extracts may express seriousness as Yes/No.
                label = row['SERIOUSNESS_ENG'].casefold()
                row['SERIOUSNESS_ENG'] = {'yes': 'Serious', 'no': 'Not Serious'}.get(label, row['SERIOUSNESS_ENG'])
                writer.writerow(row)
        if not ids:
            raise ValueError('No reports selected for this date range.')
        counts['reports'] = len(ids)
        for name, filename, columns, fields, pk in (
            ('report_drugs', 'Report_Drug.txt', DRUGS, DRUG_FIELDS, 'REPORT_DRUG_ID'),
            ('reactions', 'Reactions.txt', REACTIONS, REACTION_FIELDS, 'REACTION_ID'),
        ):
            child_ids = set()
            with (temp / f'{name}.csv').open('w', encoding='utf-8', newline='') as out:
                writer = csv.DictWriter(out, fields, extrasaction='ignore')
                writer.writeheader()
                for row in read_rows(archive, filename, columns, encoding, recovered):
                    if row['REPORT_ID'] not in ids:
                        continue
                    key = row[pk]
                    if not key or key in child_ids:
                        raise ValueError(f'Missing or duplicate selected {pk}; review source.')
                    child_ids.add(key)
                    writer.writerow(row)
            counts[name] = len(child_ids)
        with source.open('rb') as inp:
            digest = hashlib.file_digest(inp, 'sha256').hexdigest()
        provenance = {
            'source': 'Health Canada, Canada Vigilance Adverse Reaction Online Database',
            'source_archive': source.name, 'sha256': digest,
            'initial_receipt_start': start.isoformat(), 'initial_receipt_end': end.isoformat(),
            'recovered_quoted_records': recovered,
            'counts': counts, 'source_reports_without_initial_receipt_date': missing_date,
            'note': 'Child records are retained only for selected report IDs. Source counts can change between releases.',
        }
        (temp / 'provenance.json').write_text(json.dumps(provenance, indent=2) + '\n')
        for name in names:
            (temp / name).replace(output / name)
    return provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='Downloaded official ZIP')
    parser.add_argument('--output', type=Path, default=Path('data/raw'))
    parser.add_argument('--start', type=date.fromisoformat, default=date(2024, 1, 1))
    parser.add_argument('--end', type=date.fromisoformat, default=date(2025, 12, 31))
    parser.add_argument('--encoding', default='utf-8-sig')
    args = parser.parse_args()
    print(json.dumps(prepare(args.archive, args.output, args.start, args.end, args.encoding), indent=2))


if __name__ == '__main__':
    main()
