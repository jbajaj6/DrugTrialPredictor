"""Render authenticated, already-accepted development estimates; never fit models."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGES = {
    'completion': ('b33_full_models_2026-11-27_v1',
                   'd187100c14530d0c0135aa223ccf4f0d12d170853ef22d648bd64e8b88c42624',
                   'aggregate_metrics.json'),
    'progression': ('b34_full_2026-11-27_v1',
                    '085e2cded3bce57772229f59670c9eb9dd5ba3fd5108c919ace954f8b3190908',
                    'metrics.json'),
}


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load_metrics(directory: Path, manifest_sha: str, filename: str) -> list[dict]:
    if sha(directory / 'manifest.json') != manifest_sha:
        raise ValueError('Accepted manifest mismatch')
    manifest = json.loads((directory / 'manifest.json').read_text())
    if sha(directory / filename) != manifest['output_sha256'][filename]:
        raise ValueError('Accepted metric content mismatch')
    return json.loads((directory / filename).read_text())


def select_pair(rows: list[dict], filters: dict, group_column: str,
                groups: tuple[str, str], support: tuple[str, ...]) -> tuple[dict, dict]:
    result = []
    for group in groups:
        matches = [r for r in rows if all(r.get(k) == v for k, v in filters.items())
                   and r.get(group_column) == group]
        if len(matches) != 1:
            raise ValueError(f'Expected one accepted estimate per group: {filters}/{group}')
        result.append(matches[0])
    if any(result[0][key] != result[1][key] for key in support):
        raise ValueError('Unmatched comparison support')
    return result[0], result[1]


def build(out: Path, publish: Path | None = None) -> dict:
    """Only aggregate JSON enters this renderer; no trial rows or outcome IO."""
    out = out.resolve()
    if out.parent != (ROOT / 'data/processed').resolve() or not out.name.startswith('b37_'):
        raise ValueError('Require a fresh task-owned data/processed/b37_* output')
    if out.exists():
        raise FileExistsError(out)
    if publish is not None and publish.resolve() != (ROOT / 'visualizations').resolve():
        raise ValueError('Only the project visualizations directory is publishable')
    metrics, provenance = {}, {}
    for task, (dirname, pin, filename) in STAGES.items():
        directory = ROOT / 'data/processed' / dirname
        metrics[task] = load_metrics(directory, pin, filename)
        provenance[task] = {'directory': dirname, 'manifest_sha256': pin,
                            'metrics_sha256': sha(directory / filename)}
    pairs = []
    for phase in ('PHASE1', 'PHASE2', 'PHASE3', 'POOLED'):
        for model in ('random_forest', 'hist_gradient_boosting'):
            before, after = select_pair(metrics['completion'], {'phase': phase, 'model': model},
                                        'feature_set', ('design', 'design+sponsor'),
                                        ('n', 'completed', 'stopped'))
            pairs.append({'task': 'completion', 'phase': phase, 'model': model,
                          'before': before, 'after': after})
    for cohort in ('broad', 'cleaner', 'component'):
        before, after = select_pair(metrics['progression'], {'cohort': cohort, 'model': 'hgb200', 'phase': 'pooled'},
                                    'feature_group', ('design', 'design_history'), ('n', 'positive'))
        pairs.append({'task': 'progression', 'cohort': cohort, 'before': before, 'after': after})
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
    out.mkdir(parents=True)
    colors = ('#36658c', '#bd5b21')
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.8), layout='constrained')
    for axis, metric, title in zip(axes, ('auc_completion', 'brier'),
                                   ('Ranking: AUC (higher is better)', 'Probability error: Brier (lower is better)')):
        for mi, model in enumerate(('random_forest', 'hist_gradient_boosting')):
            group = [r for r in pairs if r.get('model') == model]
            for i, row in enumerate(group):
                y = i + (mi - .5) * .22
                values = [row['before'][metric], row['after'][metric]]
                axis.plot(values, [y, y], color=colors[mi], alpha=.6)
                axis.scatter(values[0], y, facecolors='none', edgecolors=colors[mi], s=45)
                axis.scatter(values[1], y, color=colors[mi], s=45)
        axis.set_yticks(range(4), ['Phase 1 (n=4,536)', 'Phase 2 (n=4,855)', 'Phase 3 (n=2,935)', 'Pooled (n=12,326)'])
        axis.invert_yaxis()
        axis.set_title(title)
        axis.grid(axis='x', alpha=.2)
    axes[0].set_xlim(.49, .81)
    axes[0].axvline(.8, linestyle=':', color='#666666', label='0.80 aspiration')
    axes[1].set_xlim(.12, .22)
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], color=colors[0], label='Random forest'),
                        Line2D([], [], color=colors[1], label='Gradient boosting'),
                        Line2D([], [], marker='o', markerfacecolor='none', color='#555555', linestyle='', label='Design only'),
                        Line2D([], [], marker='o', color='#555555', linestyle='', label='+ Sponsor history')],
               loc='outside lower center', ncol=4)
    fig.suptitle('Completion: accepted development comparisons, not accuracy percentages')
    fig.savefig(out / 'completion-checkpoint.png', dpi=150)
    plt.close(fig)
    fig, axis = plt.subplots(figsize=(9, 4.6), layout='constrained')
    selected = [r for r in pairs if r['task'] == 'progression']
    for i, row in enumerate(selected):
        vals = [row['before']['auc'], row['after']['auc']]
        axis.plot(vals, [i, i], color=colors[0])
        axis.scatter(vals[0], i, facecolors='none', edgecolors=colors[0], s=65)
        axis.scatter(vals[1], i, color=colors[0], s=65)
        axis.annotate(f'{vals[0]:.3f} → {vals[1]:.3f}', (max(vals)+.008, i), va='center')
    axis.set_yticks(range(3), ['Broad names', 'Cleaner-name sensitivity', 'Connected-component sensitivity'])
    axis.invert_yaxis()
    axis.set_xlim(.49, .81)
    axis.axvline(.8, linestyle=':', color='#666666')
    axis.set_xlabel('AUC: design only (open) → design + earlier registrations (filled)')
    axis.set_title('Same-name progression: sensitivity to grouping\nHGB200; registry surrogate, not verified drug advancement')
    axis.grid(axis='x', alpha=.2)
    fig.savefig(out / 'progression-checkpoint.png', dpi=150)
    plt.close(fig)
    report = {'source_pins': provenance, 'comparisons': pairs,
              'limits': ['Development-adaptive estimates; no final holdout score.',
                         'AUC is not the percentage of trials correctly classified.',
                         'Pooled predictions come from pooled models, not concatenated phase models.',
                         'Registry-name progression is not confirmed molecular/program progression.',
                         'Observed outcomes exclude unknown/censored records; selection can bias generalization.'],
              'attribution': 'Anamnesis Clinical Trials Version History, CC BY-NC 4.0; underlying records ClinicalTrials.gov.'}
    (out / 'report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    if publish is not None:
        for filename in ('completion-checkpoint.png', 'progression-checkpoint.png'):
            target = publish / filename
            # These two explicitly selected presentation views may be refreshed;
            # each original build and its manifest stays in its fresh run directory.
            target.write_bytes((out / filename).read_bytes())
    manifest = {'code_sha256': sha(Path(__file__)), 'sources': provenance,
                'output_sha256': {p.name: sha(p) for p in sorted(out.iterdir())}}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return {'out': str(out), 'comparisons': len(pairs), 'model_fits': 0}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--publish', type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.out, args.publish)))


if __name__ == '__main__':
    main()
