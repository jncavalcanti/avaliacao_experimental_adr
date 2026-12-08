import argparse
import csv
import html
import math
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
THREADS = (1, 2, 4, 8)
REPETITIONS = tuple(range(1, 11))
CSV_NAMES = {
    "PC_8gb": "resultados_8gb_wsl2_vs_docker_vmm.csv",
    "PC_16gb": "resultados_16gb_wsl2_vs_docker_vmm.csv",
}
SUPPLEMENTAL_CSV_NAME = "resultados_4gb_multicontainer.csv"
MULTICONTAINER_REPETITIONS = tuple(range(1, 6))
MULTICONTAINER_SERIES = (
    ("Docker VMM", 1, "Docker VMM — 1 container"),
    ("Docker VMM", 4, "Docker VMM — 4 containers"),
    ("WSL2", 1, "WSL2 — 1 container"),
    ("WSL2", 4, "WSL2 — 4 containers"),
)
PLATFORM_CONFIGS = {
    "PC_8gb": {
        "Docker VMM": ("Docker VMM", "4"),
        "WSL2": ("WSL2", "4"),
    },
    "PC_16gb": {
        "Docker VMM": ("Docker VMM", "4"),
        "WSL2": ("WSL2", "4"),
    },
}
COLORS = {
    "Docker VMM": "#2563a6",
    "WSL2": "#e87524",
    "Docker VMM SET": "#2563a6",
    "Docker VMM GET": "#57a0d3",
    "WSL2 SET": "#e87524",
    "WSL2 GET": "#e7ae37",
}
REDIS_COLORS = {
    "Docker VMM": "#2563a6",
    "WSL2": "#e87524",
}
REDIS_MARKER_SHAPES = {
    "Docker VMM": "circle",
    "WSL2": "diamond",
}
MULTICONTAINER_COLORS = {
    "Docker VMM — 1 container": "#2563a6",
    "Docker VMM — 4 containers": "#70a5d5",
    "WSL2 — 1 container": "#e87524",
    "WSL2 — 4 containers": "#edb073",
}
MULTICONTAINER_MARKER_SHAPES = {
    "Docker VMM — 1 container": "circle",
    "Docker VMM — 4 containers": "square",
    "WSL2 — 1 container": "diamond",
    "WSL2 — 4 containers": "triangle",
}


def average(values):
    return statistics.mean(values), statistics.stdev(values)


def load_csv_rows(csv_path, pc):
    required_fields = {
        "maquina",
        "backend",
        "memoria_gb",
        "workload",
        "repeticao",
        "concorrencia_ou_threads",
        "operacao_ou_metrica",
        "valor",
        "unidade",
    }
    with csv_path.open(encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        missing_fields = required_fields - set(reader.fieldnames or ())
        if missing_fields:
            raise ValueError(f"Colunas ausentes em {csv_path}: {', '.join(sorted(missing_fields))}")
        rows = [row for row in reader if row["valor"]]

    if not rows:
        raise ValueError(f"Nenhuma métrica com valor encontrada em {csv_path}")
    wrong_machine = [row for row in rows if row["maquina"] != pc]
    if wrong_machine:
        raise ValueError(f"O CSV {csv_path} contém máquina diferente de {pc}")
    return rows


def load_multicontainer_data(csv_path, pc):
    with csv_path.open(encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        required_fields = {
            "maquina",
            "backend",
            "memoria_gb",
            "workload",
            "repeticao",
            "containers",
            "concorrencia",
            "instancia_container",
            "operacao_ou_metrica",
            "valor",
            "fase",
        }
        missing_fields = required_fields - set(reader.fieldnames or ())
        if missing_fields:
            raise ValueError(
                f"Colunas ausentes em {csv_path}: {', '.join(sorted(missing_fields))}"
            )
        rows = [
            row
            for row in reader
            if row["maquina"] == pc and row["memoria_gb"] == "4"
        ]

    performance = {}
    host_samples = {}
    for row in rows:
        if not row["valor"]:
            continue
        series = next(
            (
                label
                for backend, containers, label in MULTICONTAINER_SERIES
                if row["backend"] == backend
                and int(row["containers"]) == containers
            ),
            None,
        )
        if series is None:
            raise ValueError(
                f"Série de backend/containers inesperada no CSV: "
                f"{row['backend']}/{row['containers']}"
            )
        workload = row["workload"]
        setting = int(row["concorrencia"])
        repetition = int(row["repeticao"])
        metric = row["operacao_ou_metrica"]
        value = float(row["valor"])
        if row["instancia_container"]:
            if workload in ("cpu", "memoria") and metric in (
                "throughput_eventos_s",
                "escrita_throughput",
            ):
                kind = "memory" if workload == "memoria" else workload
                key = (kind, series, setting, repetition, metric)
                performance[key] = performance.get(key, 0) + value
            elif workload == "io" and metric in (
                "leitura_largura_banda",
                "escrita_largura_banda",
            ):
                key = (workload, series, setting, repetition, "io_total")
                performance[key] = performance.get(key, 0) + value
            elif workload == "redis" and metric in (
                "SET_requisicoes_por_segundo",
                "GET_requisicoes_por_segundo",
            ):
                key = (workload, series, setting, repetition, metric)
                performance[key] = performance.get(key, 0) + value
        elif row["fase"] == "execucao" and metric in (
            "HostCpuPct",
            "HostMemUsadaMB",
            "BackendMemMB",
        ):
            key = (workload, series, setting, repetition, metric)
            host_samples.setdefault(key, []).append(value)

    throughput = {"cpu": {}, "memory": {}, "io": {}, "redis": {}}
    for _, _, platform in MULTICONTAINER_SERIES:
        throughput["cpu"][platform] = {}
        throughput["memory"][platform] = {}
        throughput["io"][platform] = {}
        throughput["redis"][platform] = {}
        for setting in THREADS:
            for kind, metric in (
                ("cpu", "throughput_eventos_s"),
                ("memory", "escrita_throughput"),
                ("io", "io_total"),
            ):
                values = [
                    performance.get(
                        (kind, platform, setting, repetition, metric)
                    )
                    for repetition in MULTICONTAINER_REPETITIONS
                ]
                if any(value is None for value in values):
                    raise ValueError(
                        f"Dados incompletos em {csv_path}: {kind}, "
                        f"{platform}, configuração {setting}"
                    )
                throughput[kind][platform][setting] = values
            for operation in ("SET", "GET"):
                metric = f"{operation}_requisicoes_por_segundo"
                values = [
                    performance.get(
                        ("redis", platform, setting, repetition, metric)
                    )
                    for repetition in MULTICONTAINER_REPETITIONS
                ]
                if any(value is None for value in values):
                    raise ValueError(
                        f"Dados incompletos em {csv_path}: Redis {operation}, "
                        f"{platform}, configuração {setting}"
                    )
                throughput["redis"][platform][(setting, operation)] = values

    telemetry = {
        "host_cpu": {},
        "host_memory": {},
        "backend_memory": {},
    }
    for kind, metric, reducer in (
        ("host_cpu", "HostCpuPct", statistics.mean),
        ("host_memory", "HostMemUsadaMB", max),
        ("backend_memory", "BackendMemMB", max),
    ):
        for _, _, platform in MULTICONTAINER_SERIES:
            telemetry[kind][platform] = {}
            for workload, label in (
                ("cpu", "CPU"),
                ("io", "I/O"),
                ("redis", "Redis"),
            ):
                values = []
                for repetition in MULTICONTAINER_REPETITIONS:
                    samples = host_samples.get(
                        (workload, platform, 8, repetition, metric), []
                    )
                    if not samples:
                        raise ValueError(
                            f"Telemetria incompleta em {csv_path}: {metric}, "
                            f"{workload}, {platform}, repetição {repetition}"
                        )
                    values.append(reducer(samples))
                telemetry[kind][platform][label] = values

    if not rows:
        raise ValueError(
            f"Nenhum resultado de 4 GB encontrado para {pc} em {csv_path}"
        )
    return throughput, telemetry


def available_platforms(rows, pc):
    configs = PLATFORM_CONFIGS[pc]
    available = {(row["backend"], row["memoria_gb"]) for row in rows}
    platforms = tuple(
        platform
        for platform, config in configs.items()
        if config in available
    )
    required = tuple(configs)
    missing = [platform for platform in required if platform not in platforms]
    if missing:
        raise ValueError(
            f"Séries obrigatórias ausentes nos dados de {pc}: "
            f"{', '.join(missing)}"
        )
    return platforms


def capture_metric(rows, pc, platform, workload, metric, unit, concurrency=None):
    backend, memory_gb = PLATFORM_CONFIGS[pc][platform]
    matches = [
        row
        for row in rows
        if row["backend"] == backend
        and row["memoria_gb"] == memory_gb
        and row["workload"] == workload
        and row["operacao_ou_metrica"] == metric
        and row["unidade"] == unit
        and (
            concurrency is None
            or row["concorrencia_ou_threads"] == str(concurrency)
        )
    ]
    values_by_repetition = {}
    for row in matches:
        repetition = int(row["repeticao"])
        if repetition in values_by_repetition:
            raise ValueError(
                f"Métrica duplicada no CSV: {pc}/{platform}/{workload}/"
                f"{metric}/{concurrency}/{repetition}"
            )
        values_by_repetition[repetition] = float(row["valor"])

    if set(values_by_repetition) != set(REPETITIONS):
        raise ValueError(
            f"Esperadas 10 repetições para {pc}/{platform}/{workload}/"
            f"{metric}/{concurrency}; encontradas {len(values_by_repetition)}"
        )
    return [values_by_repetition[repetition] for repetition in REPETITIONS]


def collect_data(rows, pc, platforms):
    data = {"cpu": {}, "memory": {}, "io": {}, "redis": {}}
    for platform in platforms:
        data["cpu"][platform] = {
            threads: capture_metric(
                rows, pc, platform, "cpu", "throughput_eventos_s",
                "eventos/s", threads,
            )
            for threads in THREADS
        }
        data["memory"][platform] = {
            threads: capture_metric(
                rows, pc, platform, "memoria", "escrita_throughput",
                "MiB/s", threads,
            )
            for threads in THREADS
        }
        data["io"][platform] = {
            operation: capture_metric(
                rows, pc, platform, "io", metric, "MiB/s",
            )
            for operation, metric in (
                ("READ", "leitura_largura_banda"),
                ("WRITE", "escrita_largura_banda"),
            )
        }
        data["redis"][platform] = {
            (clients, operation): capture_metric(
                rows, pc, platform, "redis",
                f"{operation}_requisicoes_por_segundo",
                "requisicoes/s", clients,
            )
            for clients in THREADS
            for operation in ("SET", "GET")
        }
    return data


def number(value):
    if abs(value) >= 10000:
        return f"{value / 1000:.0f}k"
    if abs(value) >= 1000:
        return f"{value / 1000:.1f}k"
    if abs(value) >= 100:
        return f"{value:.0f}"
    if abs(value) >= 10:
        return f"{value:.1f}"
    return f"{value:.2f}"


def text(x, y, value, size=13, anchor="middle", weight="normal", color="#273449"):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
        f'font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}">{html.escape(str(value))}</text>'
    )


def line(x1, y1, x2, y2, color="#dce3eb", width=1, dash=None):
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="{color}" stroke-width="{width}"{dash_attr}/>'
    )


def circle(x, y, color, radius=4):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{color}" stroke="white" stroke-width="1.5"/>'


def marker(x, y, color, shape, size=5):
    if shape == "square":
        return (
            f'<rect x="{x - size:.1f}" y="{y - size:.1f}" width="{size * 2}" '
            f'height="{size * 2}" fill="{color}" stroke="white" stroke-width="1.5"/>'
        )
    if shape == "triangle":
        points = f"{x:.1f},{y - size:.1f} {x - size:.1f},{y + size:.1f} {x + size:.1f},{y + size:.1f}"
        return f'<polygon points="{points}" fill="{color}" stroke="white" stroke-width="1.5"/>'
    if shape == "diamond":
        points = f"{x:.1f},{y - size:.1f} {x + size:.1f},{y:.1f} {x:.1f},{y + size:.1f} {x - size:.1f},{y:.1f}"
        return f'<polygon points="{points}" fill="{color}" stroke="white" stroke-width="1.5"/>'
    return circle(x, y, color, size)


def marker_shape(platform):
    return {
        "Docker VMM": "circle",
        "WSL2": "diamond",
        "1 container": "circle",
        "4 containers": "square",
        "Docker VMM — 1 container": "circle",
        "Docker VMM — 4 containers": "square",
        "WSL2 — 1 container": "diamond",
        "WSL2 — 4 containers": "triangle",
    }[platform]


def panel_base(x, y, width, height, title, ylabel, maximum, x_values, x_label):
    parts = [
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="12" fill="white" stroke="#dce3eb"/>',
        text(x + 20, y + 29, title, 18, "start", "bold"),
    ]
    left, right = x + 76, x + width - 25
    top, bottom = y + 84, y + height - 58
    tick_count = 5
    for index in range(tick_count + 1):
        value = maximum * index / tick_count
        py = bottom - (bottom - top) * index / tick_count
        parts.append(line(left, py, right, py, "#e8edf2"))
        parts.append(text(left - 10, py + 4, number(value), 11, "end", color="#64748b"))
    parts.extend(
        [
            line(left, top, left, bottom, "#8795a5"),
            line(left, bottom, right, bottom, "#8795a5"),
            f'<text x="{x + 18}" y="{(top + bottom) / 2}" transform="rotate(-90 {x + 18} {(top + bottom) / 2})" '
            'font-family="Arial, sans-serif" font-size="12" fill="#475569">'
            f"{html.escape(ylabel)}</text>",
            text((left + right) / 2, y + height - 14, x_label, 12, color="#475569"),
        ]
    )
    positions = {}
    if len(x_values) == 1:
        positions[x_values[0]] = (left + right) / 2
    else:
        for index, value in enumerate(x_values):
            px = left + (right - left) * index / (len(x_values) - 1)
            positions[value] = px
            parts.append(line(px, bottom, px, bottom + 4, "#8795a5"))
            parts.append(text(px, bottom + 19, value, 11, color="#475569"))
    return parts, (left, top, right, bottom), positions


def draw_error_bar(parts, x, y, sd, scale, color):
    delta = sd * scale
    parts.extend(
        [
            line(x, y - delta, x, y + delta, color, 1.5),
            line(x - 4, y - delta, x + 4, y - delta, color, 1.5),
            line(x - 4, y + delta, x + 4, y + delta, color, 1.5),
        ]
    )


def add_legend(parts, entries, x, y, columns=2, column_width=160):
    for index, (label, color, dashed) in enumerate(entries):
        column, row = index % columns, index // columns
        lx, ly = x + column * column_width, y + row * 20
        parts.append(line(lx, ly, lx + 20, ly, color, 2.5, "5 4" if dashed else None))
        legend_platform = label
        for operation in (" GET", " SET"):
            if legend_platform.endswith(operation):
                legend_platform = legend_platform[: -len(operation)]
                break
        shape = marker_shape(legend_platform)
        parts.append(marker(lx + 10, ly, color, shape, 3.5))
        parts.append(text(lx + 27, ly + 4, label, 11, "start"))


def draw_lines(
    data,
    kind,
    title,
    ylabel,
    x_values,
    x_label,
    x,
    y,
    width,
    height,
    series,
    *,
    series_colors=None,
    series_shapes=None,
    legend_labels=None,
    legend_columns=None,
    legend_start_offset=None,
    legend_column_width=160,
    axis_maximum=None,
):
    largest = max(
        average(
            data[kind][platform][x_value]
            if metric is None
            else data[kind][platform][(x_value, metric)]
        )[0]
        + average(
            data[kind][platform][x_value]
            if metric is None
            else data[kind][platform][(x_value, metric)]
        )[1]
        for platform, metric in series
        for x_value in x_values
    )
    maximum = axis_maximum or math.ceil(largest * 1.12 / (10 ** math.floor(math.log10(largest)))) * (10 ** math.floor(math.log10(largest)))
    parts, bounds, positions = panel_base(x, y, width, height, title, ylabel, maximum, x_values, x_label)
    left, top, right, bottom = bounds
    scale = (bottom - top) / maximum
    platform_order = tuple(dict.fromkeys(platform for platform, _ in series))
    for platform, metric in series:
        color = (
            series_colors[platform]
            if series_colors is not None
            else COLORS[f"{platform} {metric}"] if metric else COLORS[platform]
        )
        offset = (platform_order.index(platform) - (len(platform_order) - 1) / 2) * 6
        shape = (
            series_shapes[platform]
            if series_shapes is not None
            else marker_shape(platform)
        )
        points = []
        for x_value in x_values:
            values = data[kind][platform][x_value] if metric is None else data[kind][platform][(x_value, metric)]
            mean, sd = average(values)
            px = positions[x_value] + offset
            py = bottom - mean * scale
            draw_error_bar(parts, px, py, sd, scale, color)
            points.append((px, py))
        for first, second in zip(points, points[1:]):
            parts.append(
                line(
                    first[0],
                    first[1],
                    second[0],
                    second[1],
                    color,
                    2.5,
                    "6 4" if metric == "GET" and series_colors is None else None,
                )
            )
        for px, py in points:
            parts.append(marker(px, py, color, shape))
    legend_y = y + 50
    legend_columns = legend_columns or min(len(series), 4)
    add_legend(
        parts,
        [
            (
                legend_labels[index]
                if legend_labels is not None
                else f"{platform} {metric}" if metric else platform,
                series_colors[platform]
                if series_colors is not None
                else COLORS[f"{platform} {metric}"] if metric else COLORS[platform],
                metric == "GET",
            )
            for index, (platform, metric) in enumerate(series)
        ],
        x
        + (
            legend_start_offset
            if legend_start_offset is not None
            else 10 if legend_columns > 2 else 115
        ),
        legend_y,
        columns=legend_columns,
        column_width=legend_column_width,
    )
    return parts


def render_redis(data, platforms, pc):
    width, height = 930, 560
    largest = max(
        average(data["redis"][platform][(clients, operation)])[0]
        + average(data["redis"][platform][(clients, operation)])[1]
        for platform in platforms
        for clients in THREADS
        for operation in ("SET", "GET")
    )
    axis_maximum = math.ceil(largest * 1.12 / 25000) * 25000
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f3f6fa"/>',
        text(width / 2, 43, f"Desempenho do Redis — {pc}", 27, weight="bold", color="#172b4d"),
        text(
            width / 2,
            70,
            "SET e GET separados; média de 10 repetições; barras de erro = desvio-padrão",
            14,
            color="#526175",
        ),
    ]
    for operation, x in (("SET", 15), ("GET", 480)):
        parts.extend(
            draw_lines(
                data,
                "redis",
                f"Redis — {operation}",
                "requisições/s",
                THREADS,
                "Clientes",
                x,
                80,
                435,
                450,
                [(platform, operation) for platform in platforms],
                series_colors=REDIS_COLORS,
                series_shapes=REDIS_MARKER_SHAPES,
                legend_labels=platforms,
                legend_columns=2,
                legend_start_offset=10,
                legend_column_width=170,
                axis_maximum=axis_maximum,
            )
        )
    parts.extend(
        [
            text(
                width / 2,
                545,
                "Cada linha representa uma configuração; compare cores e marcadores pela legenda.",
                12,
                color="#64748b",
            ),
            "</svg>",
        ]
    )
    return "\n".join(parts)


def draw_io_subplot(parts, data, platforms, left, right, top, bottom, maximum):
    scale = (bottom - top) / maximum
    for index in range(6):
        value = maximum * index / 5
        py = bottom - value * scale
        parts.append(line(left, py, right, py, "#e8edf2"))
        label = f"{value:.0f}" if value.is_integer() else f"{value:.1f}"
        parts.append(text(left - 8, py + 4, label, 10, "end", color="#64748b"))
    parts.extend(
        [
            line(left, top, left, bottom, "#8795a5"),
            line(left, bottom, right, bottom, "#8795a5"),
        ]
    )
    group_centers = [left + (right - left) * (index + 0.5) / 2 for index in range(2)]
    bar_width = 42 if len(platforms) == 1 else 22
    bar_gap = 8
    for index, operation in enumerate(("READ", "WRITE")):
        center = group_centers[index]
        parts.append(text(center, bottom + 19, "Leitura" if operation == "READ" else "Escrita", 10, color="#475569"))
        for platform_index, platform in enumerate(platforms):
            mean, sd = average(data["io"][platform][operation])
            px = center + (platform_index - (len(platforms) - 1) / 2) * (bar_width + bar_gap)
            py = bottom - mean * scale
            parts.append(
                f'<rect x="{px - bar_width / 2:.1f}" y="{py:.1f}" width="{bar_width}" '
                f'height="{bottom - py:.1f}" rx="3" fill="{COLORS[platform]}"/>'
            )
            draw_error_bar(parts, px, py, sd, scale, COLORS[platform])
            label_y = py - sd * scale - 9
            parts.append(text(px, label_y, number(mean), 9, weight="bold", color=COLORS[platform]))


def draw_io(data, platforms, x, y, width, height):
    docker_platforms = tuple(
        platform for platform in platforms if platform.startswith("Docker VMM")
    )
    wsl_platforms = tuple(
        platform for platform in platforms if platform.startswith("WSL2")
    )
    docker_max = max(
        average(data["io"][platform][operation])[0] + average(data["io"][platform][operation])[1]
        for platform in docker_platforms
        for operation in ("READ", "WRITE")
    )
    docker_max = math.ceil(docker_max * 1.12 / (10 ** math.floor(math.log10(docker_max)))) * (10 ** math.floor(math.log10(docker_max)))
    wsl_max_value = max(
        average(data["io"][platform][operation])[0] + average(data["io"][platform][operation])[1]
        for platform in wsl_platforms
        for operation in ("READ", "WRITE")
    )
    wsl_max = max(5, math.ceil(wsl_max_value * 1.1 / 5) * 5)

    parts = [
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="12" fill="white" stroke="#dce3eb"/>',
        text(x + 20, y + 29, "I/O — largura de banda", 18, "start", "bold"),
    ]
    add_legend(
        parts,
        [(name, COLORS[name], False) for name in platforms],
        x + (20 if len(platforms) >= 4 else 75 if len(platforms) == 3 else 160),
        y + 58,
        columns=len(platforms),
    )
    top, bottom = y + 124, y + height - 58
    left_plot = (x + 48, x + width * 0.46)
    right_plot = (x + width * 0.59, x + width - 18)
    parts.append(text(sum(left_plot) / 2, y + 105, f"Docker VMM (0–{docker_max} MiB/s)", 11, weight="bold"))
    parts.append(text(sum(right_plot) / 2, y + 105, f"WSL2 ampliado (0–{wsl_max} MiB/s)", 11, weight="bold"))
    parts.append(
        f'<text x="{x + 17}" y="{(top + bottom) / 2}" transform="rotate(-90 {x + 17} {(top + bottom) / 2})" '
        'font-family="Arial, sans-serif" font-size="12" fill="#475569">MiB/s</text>'
    )
    draw_io_subplot(parts, data, docker_platforms, *left_plot, top, bottom, docker_max)
    draw_io_subplot(parts, data, wsl_platforms, *right_plot, top, bottom, wsl_max)
    return parts


def render(data, platforms, pc):
    width, height = 1440, 960
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f3f6fa"/>',
        text(width / 2, 43, f"Resultados dos benchmarks — {pc}", 27, weight="bold", color="#172b4d"),
        text(width / 2, 70, "Média de 10 repetições por configuração; barras de erro = desvio-padrão", 14, color="#526175"),
    ]
    panel_width, panel_height = 660, 385
    parts.extend(
        draw_lines(
            data, "cpu", "CPU — sysbench", "eventos/s", THREADS, "Threads",
            45, 100, panel_width, panel_height,
            [(platform, None) for platform in platforms],
        )
    )
    parts.extend(
        draw_lines(
            data, "memory", "Memória — sysbench", "MiB/s", THREADS, "Threads",
            735, 100, panel_width, panel_height,
            [(platform, None) for platform in platforms],
        )
    )
    parts.extend(draw_io(data, platforms, 45, 510, panel_width, panel_height))
    parts.extend(
        draw_lines(
            data, "redis", "Redis — redis-benchmark", "requisições/s", THREADS, "Clientes",
            735, 510, panel_width, panel_height,
            [(platform, operation) for platform in platforms for operation in ("SET", "GET")],
        )
    )
    parts.extend(
        [
            text(width / 2, 932, "I/O mostra a largura de banda total (READ/WRITE); os painéis usam escalas independentes para facilitar a leitura.", 12, color="#64748b"),
            "</svg>",
        ]
    )
    return "\n".join(parts)


def render_multicontainer(data, pc):
    width, height = 1460, 1240
    labels = [label for _, _, label in MULTICONTAINER_SERIES]
    series = [(label, None) for label in labels]
    colors = MULTICONTAINER_COLORS
    shapes = MULTICONTAINER_MARKER_SHAPES
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f3f6fa"/>',
        text(width / 2, 43, f"Benchmarks em 4 GB — {pc}", 26, weight="bold", color="#172b4d"),
        text(width / 2, 70, "Docker VMM e WSL2; throughput agregado por container; média de 5 repetições ± desvio-padrão", 14, color="#526175"),
    ]
    panel_width, panel_height = 670, 335
    panels = (
        ("cpu", "CPU — sysbench", "eventos/s", "Threads", 35, 100),
        ("memory", "Memória — sysbench", "MiB/s", "Threads", 755, 100),
        ("io", "I/O — fio, leitura + escrita", "MiB/s", "Jobs por container", 35, 465),
    )
    for kind, title, ylabel, xlabel, x, y in panels:
        parts.extend(
            draw_lines(
                data,
                kind,
                title,
                ylabel,
                THREADS,
                xlabel,
                x,
                y,
                panel_width,
                panel_height,
                series,
                series_colors=colors,
                series_shapes=shapes,
                legend_labels=labels,
                legend_columns=2,
                legend_start_offset=15,
                legend_column_width=230,
            )
        )

    resource_x = ("CPU", "I/O", "Redis")
    resource_panels = (
        ("host_cpu", "Uso médio de CPU do host", "%", 30),
        ("host_memory", "Pico de RAM usada no host", "MB", 510),
        ("backend_memory", "Pico de memória do backend", "MB", 990),
    )
    for kind, title, ylabel, x in resource_panels:
        parts.extend(
            draw_lines(
                data,
                kind,
                title,
                ylabel,
                resource_x,
                "Workload (concorrência 8)",
                x,
                830,
                440,
                325,
                series,
                series_colors=colors,
                series_shapes=shapes,
                legend_labels=labels,
                legend_columns=2,
                legend_start_offset=10,
                legend_column_width=215,
            )
        )
    parts.extend(
        [
            text(
                width / 2,
                1180,
                "Telemetria: médias/picos por execução, somente com concorrência 8; memória não exibida porque o teste terminou antes de uma amostra sob carga.",
                11,
                color="#64748b",
            ),
            text(
                width / 2,
                1200,
                "I/O usa volume Docker; não comparar diretamente com medições de bind mount. Redis está no gráfico dedicado.",
                11,
                color="#64748b",
            ),
            "</svg>",
        ]
    )
    return "\n".join(parts)


def render_multicontainer_redis(data, pc):
    width, height = 1460, 630
    labels = [label for _, _, label in MULTICONTAINER_SERIES]
    colors = MULTICONTAINER_COLORS
    shapes = MULTICONTAINER_MARKER_SHAPES
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f3f6fa"/>',
        text(width / 2, 43, f"Redis em 4 GB — {pc}", 26, weight="bold", color="#172b4d"),
        text(width / 2, 70, "Requisições/s agregadas entre instâncias; média de 5 repetições ± desvio-padrão", 14, color="#526175"),
    ]
    for operation, x in (("SET", 35), ("GET", 755)):
        parts.extend(
            draw_lines(
                data,
                "redis",
                f"Redis — {operation}",
                "requisições/s",
                THREADS,
                "Clientes por container",
                x,
                100,
                670,
                455,
                [(label, operation) for label in labels],
                series_colors=colors,
                series_shapes=shapes,
                legend_labels=labels,
                legend_columns=2,
                legend_start_offset=15,
                legend_column_width=230,
            )
        )
    parts.extend(
        [
            text(width / 2, 600, "Cada container executa uma instância/cliente Redis independente; o total aumenta com o número de instâncias.", 12, color="#64748b"),
            "</svg>",
        ]
    )
    return "\n".join(parts)


def print_summary(data, platforms):
    for kind in ("cpu", "memory"):
        print(f"\n{kind}:")
        for setting in THREADS:
            values = [
                f"{platform}={average(data[kind][platform][setting])[0]:.2f}"
                for platform in platforms
            ]
            print(f"  {setting}: " + ", ".join(values))
    print("\nI/O (MiB/s):")
    for operation in ("READ", "WRITE"):
        values = [
            f"{platform}={average(data['io'][platform][operation])[0]:.2f}"
            for platform in platforms
        ]
        print(f"  {operation}: " + ", ".join(values))
    print("\nRedis (requisições/s):")
    for clients in THREADS:
        for operation in ("SET", "GET"):
            values = [
                f"{platform}={average(data['redis'][platform][(clients, operation)])[0]:.2f}"
                for platform in platforms
            ]
            print(f"  {clients} clientes {operation}: " + ", ".join(values))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Gera gráficos dos logs atuais de 4 GB para os dois backends."
    )
    parser.add_argument("pc", choices=("PC_8gb", "PC_16gb"), nargs="?", default="PC_8gb")
    parser.add_argument(
        "--redis-only",
        action="store_true",
        help="Gera somente o gráfico detalhado de Redis.",
    )
    args = parser.parse_args()
    results = ROOT / "resultados_preliminares" / args.pc
    csv_path = ROOT / "resultados_preliminares" / SUPPLEMENTAL_CSV_NAME
    throughput_data, telemetry_data = load_multicontainer_data(csv_path, args.pc)
    benchmark_data = {**throughput_data, **telemetry_data}
    redis_output = results / f"grafico_redis_4gb_multicontainer_{args.pc.lower()}.svg"
    if args.redis_only:
        redis_output.write_text(
            render_multicontainer_redis(benchmark_data, args.pc),
            encoding="utf-8",
        )
        print(f"Gráfico Redis salvo em: {redis_output}")
    else:
        standard_output = results / f"grafico_4gb_multicontainer_{args.pc.lower()}.svg"
        standard_output.write_text(
            render_multicontainer(benchmark_data, args.pc),
            encoding="utf-8",
        )
        redis_output.write_text(
            render_multicontainer_redis(benchmark_data, args.pc),
            encoding="utf-8",
        )
        print(f"Gráfico salvo em: {standard_output}")
        print(f"Gráfico Redis salvo em: {redis_output}")
    print(f"CSV utilizado: {csv_path}")
