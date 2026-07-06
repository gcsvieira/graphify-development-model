#!/usr/bin/env python3
"""
Graphify Pipeline Compiler
Auto-generates the codebase knowledge graph, detects communities,
labels them dynamically, and generates interactive HTML and report views.
"""

import sys
import os
import json
from pathlib import Path
from datetime import datetime, timezone
import subprocess
import re

def ensure_correct_interpreter():
    try:
        import graphify
        return  # Already in correct environment
    except ImportError:
        pass

    interpreters = []
    
    # 1. Read cached interpreter path
    cached = Path('graphify-out/.graphify_python')
    if cached.exists():
        p = cached.read_text(encoding='utf-8').strip()
        if p and Path(p).exists():
            interpreters.append(p)
            
    # 2. Check shebang from graphify binary
    try:
        graphify_bin = subprocess.run(["which", "graphify"], capture_output=True, text=True).stdout.strip()
        if graphify_bin and Path(graphify_bin).exists():
            with open(graphify_bin, 'r', errors='ignore') as f:
                first_line = f.readline()
                if first_line.startswith('#!'):
                    p = first_line[2:].strip()
                    if p and Path(p).exists():
                        interpreters.append(p)
    except Exception:
        pass
                    
    # 3. Check uv tool Python path
    try:
        if subprocess.run(["which", "uv"], capture_output=True).returncode == 0:
            uv_py = subprocess.run(
                ["uv", "tool", "run", "graphifyy", "python", "-c", "import sys; print(sys.executable)"],
                capture_output=True, text=True
            ).stdout.strip()
            if uv_py and Path(uv_py).exists():
                interpreters.append(uv_py)
    except Exception:
        pass

    # Try to re-execute with found interpreters
    for py in interpreters:
        try:
            res = subprocess.run([py, "-c", "import graphify"], capture_output=True)
            if res.returncode == 0:
                print(f"Re-executing pipeline with interpreter: {py}")
                os.execv(py, [py] + sys.argv)
        except Exception:
            continue

    # If still not found, try to install it locally
    print("Graphify package not found. Attempting to install graphifyy in this environment...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "graphifyy", "-q"])
        import graphify
        return
    except Exception as e:
        print(f"Failed to install graphifyy: {e}")
        print("Please run scripts/graphify_pipeline.py with the correct Python interpreter.")
        sys.exit(1)

# Ensure environment is setup before anything else
ensure_correct_interpreter()

from graphify.detect import detect, save_manifest
from graphify.extract import collect_files, extract
from graphify.build import build_from_json
from graphify.cluster import cluster, score_all
from graphify.analyze import god_nodes, surprising_connections, suggest_questions
from graphify.report import generate
from graphify.export import to_json

def split_camel_snake(s):
    # Split by underscore, dot, hyphen, or slash
    parts = re.split(r'[_./-]', s)
    words = []
    for p in parts:
        # Split CamelCase
        camel_parts = re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|\b)', p)
        if camel_parts:
            words.extend(camel_parts)
        else:
            words.append(p)
    return [w.lower() for w in words if w]

def generate_community_label(nodes, cid):
    from collections import Counter
    stopwords = {
        'src', 'lib', 'app', 'components', 'route', 'page', 'task', 'moc', 
        'knowledge', 'base', 'test', 'tests', 'spec', 'py', 'ts', 'tsx', 
        'js', 'json', 'yml', 'yaml', 'md', 'sh', 'css', 'html', 'get', 'post', 
        'delete', 'patch', 'put', 'id', 'api', 'props', 'context', 'provider',
        'dependency', 'dependencies', 'rule', 'rules', 'file', 'files', 'helper',
        'helpers', 'utility', 'utilities', 'common', 'shared', 'template', 'templates'
    }
    
    all_words = []
    for n in nodes:
        all_words.extend(split_camel_snake(n))
        
    filtered = [w for w in all_words if w not in stopwords and len(w) > 2]
    
    if not filtered:
        prefixes = [split_camel_snake(n)[0] for n in nodes if split_camel_snake(n)]
        if prefixes:
            most_common = Counter(prefixes).most_common(1)[0][0]
            return f"Community {cid} ({most_common.capitalize()})"
        return f"Community {cid}"
        
    counts = Counter(filtered).most_common(2)
    top_words = [w[0].capitalize() for w in counts]
    
    if len(top_words) == 1:
        return f"{top_words[0]} Modules"
    else:
        return f"{top_words[0]} & {top_words[1]}"

def main():
    target_path = Path('.')
    out_dir = Path('graphify-out')
    out_dir.mkdir(exist_ok=True)

    # Step 2: Detect files
    print("Detecting files...")
    result_detect = detect(target_path)
    detect_file = out_dir / '.graphify_detect.json'
    detect_file.write_text(json.dumps(result_detect, ensure_ascii=False), encoding='utf-8')

    # Step 3: AST / Markdown Structural Extraction
    print("Extracting code and document structures...")
    all_files = []
    for cat in ('code', 'document'):
        for f in result_detect.get('files', {}).get(cat, []):
            all_files.extend(collect_files(Path(f)) if Path(f).is_dir() else [Path(f)])

    if all_files:
        extraction = extract(all_files, cache_root=target_path)
    else:
        extraction = {'nodes':[], 'edges':[], 'hyperedges':[], 'input_tokens':0, 'output_tokens':0}

    # Step 4: Build graph & cluster
    print("Building graph and detecting communities...")
    G = build_from_json(extraction, root=str(target_path), directed=False)
    if G.number_of_nodes() == 0:
        print("ERROR: Extraction produced 0 nodes.")
        sys.exit(1)

    communities = cluster(G)
    cohesion = score_all(G, communities)
    tokens = {'input': 0, 'output': 0}
    gods = god_nodes(G)
    surprises = surprising_connections(G, communities)

    # Step 5: Label communities dynamically
    print("Labeling communities dynamically...")
    labels = {}
    for cid_str, nodes in communities.items():
        cid = int(cid_str)
        labels[cid] = generate_community_label(nodes, cid)

    # Regenerate questions using the new labels
    questions = suggest_questions(G, communities, labels)

    # Save graph.json
    force_overwrite = (os.environ.get('GRAPHIFY_FORCE') == '1') or ('--force' in sys.argv) or ('-f' in sys.argv)
    wrote = to_json(G, communities, str(out_dir / 'graph.json'), force=force_overwrite)
    if not wrote:
        print("ERROR: Refused to shrink graphify-out/graph.json")
        sys.exit(1)

    # Generate report and write
    report = generate(G, communities, cohesion, labels, gods, surprises, result_detect, tokens, str(target_path), suggested_questions=questions)
    (out_dir / 'GRAPH_REPORT.md').write_text(report, encoding="utf-8")

    # Write labels
    labels_json = {str(k): v for k, v in labels.items()}
    (out_dir / '.graphify_labels.json').write_text(json.dumps(labels_json, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save manifest for updates
    save_manifest(result_detect.get('all_files') or result_detect['files'], root=str(target_path))

    # Update cost.json
    cost_path = out_dir / 'cost.json'
    if cost_path.exists():
        try:
            cost = json.loads(cost_path.read_text(encoding="utf-8"))
        except Exception:
            cost = {'runs': [], 'total_input_tokens': 0, 'total_output_tokens': 0}
    else:
        cost = {'runs': [], 'total_input_tokens': 0, 'total_output_tokens': 0}

    cost['runs'].append({
        'date': datetime.now(timezone.utc).isoformat(),
        'input_tokens': 0,
        'output_tokens': 0,
        'files': result_detect.get('total_files', 0),
    })
    cost_path.write_text(json.dumps(cost, indent=2, ensure_ascii=False), encoding="utf-8")

    # Step 6: Export HTML via graphify CLI
    print("Exporting interactive HTML visualization...")
    graphify_bin = subprocess.run(["which", "graphify"], capture_output=True, text=True).stdout.strip()
    if not graphify_bin:
        graphify_bin = "graphify"
    subprocess.run([graphify_bin, "export", "html"], capture_output=True)

    # Step 9: Cleanup temp files
    print("Cleaning up temporary files...")
    temp_files = [
        out_dir / '.graphify_detect.json',
        out_dir / '.graphify_labels.json'
    ]
    for p in temp_files:
        if p.exists():
            p.unlink()

    print("Graphify pipeline compiled successfully! Outputs are in graphify-out/")

if __name__ == '__main__':
    main()
