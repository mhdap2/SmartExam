import os
import json
import csv
from datetime import datetime
from django.core.management.base import BaseCommand
from django.db.models import Avg, Count, Min, Max

from exams.models import Exam, AnswerSheet, Score, Question


def safe_median(values):
    vals = sorted(values)
    n = len(vals)
    if n == 0:
        return None
    mid = n // 2
    if n % 2 == 1:
        return vals[mid]
    return (vals[mid - 1] + vals[mid]) / 2.0


class Command(BaseCommand):
    help = 'Generate per-exam and per-question analysis reports (CSV and JSON).' 

    def add_arguments(self, parser):
        parser.add_argument('--outdir', help='Output directory', default='analysis_reports')

    def handle(self, *args, **options):
        outdir = options['outdir']
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        base = os.path.join(outdir, ts)
        os.makedirs(base, exist_ok=True)

        summary = []

        for exam in Exam.objects.all().order_by('date'):
            sheets = AnswerSheet.objects.filter(exam=exam)
            totals = [s.total_score for s in sheets if s.total_score is not None]
            graded_count = sheets.filter(graded=True).count()
            count = sheets.count()
            avg = sum(totals) / len(totals) if totals else None
            med = safe_median(totals) if totals else None
            minv = min(totals) if totals else None
            maxv = max(totals) if totals else None

            exam_summary = {
                'exam_id': exam.pk,
                'title': exam.title,
                'date': exam.date.isoformat() if exam.date else None,
                'count': count,
                'graded_count': graded_count,
                'average_total': avg,
                'median_total': med,
                'min_total': minv,
                'max_total': maxv,
            }

            # Per-question stats
            questions = list(Question.objects.filter(exam=exam))
            qrows = []
            for q in questions:
                scores = list(Score.objects.filter(question=q).values_list('value', flat=True))
                numeric = [v for v in scores if v is not None]
                qavg = sum(numeric) / len(numeric) if numeric else None
                qmed = safe_median(numeric) if numeric else None
                qmin = min(numeric) if numeric else None
                qmax = max(numeric) if numeric else None
                qrows.append({
                    'question_id': q.pk,
                    'order': None,
                    'text': (q.topic[:100] + '...') if getattr(q, 'topic', None) else '',
                    'responses': len(scores),
                    'avg': qavg,
                    'median': qmed,
                    'min': qmin,
                    'max': qmax,
                })

            # write per-question CSV
            qcsv_path = os.path.join(base, f'exam_{exam.pk}_questions.csv')
            with open(qcsv_path, 'w', newline='', encoding='utf-8') as cf:
                writer = csv.writer(cf)
                writer.writerow(['question_id', 'order', 'text_snippet', 'responses', 'avg', 'median', 'min', 'max'])
                for r in qrows:
                    writer.writerow([r['question_id'], r['order'], r['text'], r['responses'], r['avg'], r['median'], r['min'], r['max']])

            # write exam summary JSON
            ej = dict(exam_summary)
            ej['questions_file'] = os.path.basename(qcsv_path)
            json_path = os.path.join(base, f'exam_{exam.pk}_summary.json')
            with open(json_path, 'w', encoding='utf-8') as jf:
                json.dump(ej, jf, ensure_ascii=False, indent=2)

            summary.append(ej)

        # write global CSV
        csv_path = os.path.join(base, 'exams_summary.csv')
        with open(csv_path, 'w', newline='', encoding='utf-8') as sf:
            writer = csv.writer(sf)
            writer.writerow(['exam_id', 'title', 'date', 'count', 'graded_count', 'average_total', 'median_total', 'min_total', 'max_total'])
            for e in summary:
                writer.writerow([e['exam_id'], e['title'], e['date'], e['count'], e['graded_count'], e['average_total'], e['median_total'], e['min_total'], e['max_total']])

        # global JSON
        with open(os.path.join(base, 'exams_summary.json'), 'w', encoding='utf-8') as gf:
            json.dump(summary, gf, ensure_ascii=False, indent=2)

        self.stdout.write(self.style.SUCCESS(f'Analysis written to {base}'))
