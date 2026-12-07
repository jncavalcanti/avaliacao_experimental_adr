import argparse
import csv
import json
import re
from datetime import datetime, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CSV_FIELDS = (
    "maquina",
    "backend",
    "memoria_gb",
    "workload",
    "repeticao",
    "concorrencia_ou_threads",
    "operacao_ou_metrica",
    "valor",
    "unidade",
)

SCENARIOS_BY_MACHINE = {
    "PC_16gb": (
        ("Docker VMM", "resultados_docker_vmm_4gb", "4"),
        ("WSL2", "resultados_wsl2", "4"),
    ),
    "PC_8gb": (
        ("Docker VMM", "resultados_docker_vmm_4gb", "4"),
        ("WSL2", "resultados_wsl2_4gb", "4"),
    ),
}
OUTPUT_NAMES = {
    "PC_16gb": "resultados_16gb_wsl2_vs_docker_vmm.csv",
    "PC_8gb": "resultados_8gb_wsl2_vs_docker_vmm.csv",
}
SUPPLEMENTAL_CSV_NAME = "resultados_4gb_multicontainer.csv"
SUPPLEMENTAL_SCENARIOS = (
    ("PC_8gb", "Docker VMM", "resultados_vmm_4gb"),
    ("PC_8gb", "WSL2", "resultados_wsl2_4gb"),
    ("PC_16gb", "Docker VMM", "resultados_docker_vmm_4gb"),
    ("PC_16gb", "WSL2", "resultados_wsl2_4gb"),
)
EXPECTED_SUPPLEMENTAL_EXECUTIONS = {
    (repetition, containers, concurrency)
    for repetition in range(1, 6)
    for containers in (1, 4)
    for concurrency in (1, 2, 4, 8)
}
SUPPLEMENTAL_FIELDS = (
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
    "unidade",
    "timestamp",
    "fase",
)
WORKLOADS = ("cpu", "memoria", "io", "redis")
PERCENTILES = (50, 95, 99)
NUMBER = r"([\d.]+)"


def read_log(path):
    content = path.read_bytes()
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = content.decode("utf-16")
    else:
        text = content.decode("utf-8-sig")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def number_or_none(value):
    return float(value) if value is not None else None


def sysbench_threads(text, path):
    match = re.search(r"Number of threads:\s*(\d+)", text)
    if match:
        return int(match.group(1))
    match = re.search(r"_threads_(\d+)\.txt$", path.name)
    return int(match.group(1)) if match else ""


def sysbench_repetition(path):
    match = re.search(r"_rep_(\d+)_", path.name)
    return int(match.group(1)) if match else ""


def add_metric(
    rows,
    machine,
    backend,
    memory_gb,
    workload,
    repetition,
    concurrency,
    metric,
    value,
    unit,
):
    rows.append(
        {
            "maquina": machine,
            "backend": backend,
            "memoria_gb": memory_gb,
            "workload": workload,
            "repeticao": repetition,
            "concorrencia_ou_threads": concurrency,
            "operacao_ou_metrica": metric,
            "valor": "" if value is None else value,
            "unidade": unit,
        }
    )


def add_percentiles(
    rows,
    machine,
    backend,
    memory_gb,
    workload,
    repetition,
    concurrency,
    prefix,
    values,
    unit,
):
    for percentile in PERCENTILES:
        add_metric(
            rows,
            machine,
            backend,
            memory_gb,
            workload,
            repetition,
            concurrency,
            f"{prefix}p{percentile}",
            values.get(percentile),
            unit,
        )


def parse_sysbench_latency(text):
    match = re.search(r"Latency \(ms\):(.*?)(?:\n\s*\n|\Z)", text, re.DOTALL)
    section = match.group(1) if match else ""
    values = {}
    for label in ("min", "avg", "max"):
        found = re.search(rf"^\s*{label}:\s*{NUMBER}", section, re.MULTILINE)
        values[label] = number_or_none(found.group(1) if found else None)

    percentiles = {}
    for found in re.finditer(
        rf"^\s*(\d+)th percentile:\s*{NUMBER}", section, re.MULTILINE
    ):
        percentiles[int(found.group(1))] = float(found.group(2))
    return values, percentiles


def parse_cpu(path, text, scenario, machine, rows):
    backend, _, memory_gb = scenario
    repetition = sysbench_repetition(path)
    concurrency = sysbench_threads(text, path)
    match = re.search(rf"events per second:\s*{NUMBER}", text)
    add_metric(
        rows,
        machine,
        backend,
        memory_gb,
        "cpu",
        repetition,
        concurrency,
        "throughput_eventos_s",
        number_or_none(match.group(1) if match else None),
        "eventos/s",
    )

    latency, percentiles = parse_sysbench_latency(text)
    for label in ("min", "avg", "max"):
        add_metric(
            rows,
            machine,
            backend,
            memory_gb,
            "cpu",
            repetition,
            concurrency,
            f"latencia_{'media' if label == 'avg' else label}",
            latency[label],
            "ms",
        )
    add_percentiles(
        rows,
        machine,
        backend,
        memory_gb,
        "cpu",
        repetition,
        concurrency,
        "",
        percentiles,
        "ms",
    )


def parse_memory(path, text, scenario, machine, rows):
    backend, _, memory_gb = scenario
    repetition = sysbench_repetition(path)
    concurrency = sysbench_threads(text, path)
    operation_match = re.search(r"^\s*operation:\s*(\w+)", text, re.MULTILINE)
    operation = operation_match.group(1).lower() if operation_match else ""
    operation_label = {"read": "leitura", "write": "escrita"}.get(operation, operation)
    match = re.search(rf"transferred\s*\(({NUMBER})\s*MiB/sec\)", text)
    prefix = f"{operation_label}_" if operation_label else ""
    add_metric(
        rows,
        machine,
        backend,
        memory_gb,
        "memoria",
        repetition,
        concurrency,
        f"{prefix}throughput",
        number_or_none(match.group(1) if match else None),
        "MiB/s",
    )

    latency, percentiles = parse_sysbench_latency(text)
    for label in ("min", "avg", "max"):
        add_metric(
            rows,
            machine,
            backend,
            memory_gb,
            "memoria",
            repetition,
            concurrency,
            f"{prefix}latencia_{'media' if label == 'avg' else label}",
            latency[label],
            "ms",
        )
    add_percentiles(
        rows,
        machine,
        backend,
        memory_gb,
        "memoria",
        repetition,
        concurrency,
        prefix,
        percentiles,
        "ms",
    )


def parse_fio_iops(section):
    match = re.search(rf"^\s*iops\s*:.*?\bavg={NUMBER}", section, re.MULTILINE)
    if match:
        return float(match.group(1))
    match = re.search(rf"^\s*(?:read|write): IOPS={NUMBER}([kKmM]?)", section, re.MULTILINE)
    if not match:
        return None
    multiplier = {"k": 1000, "m": 1000000}.get(match.group(2).lower(), 1)
    return float(match.group(1)) * multiplier


def parse_fio_section(section):
    bandwidth = re.search(
        rf"^\s*(?:read|write): IOPS=.*?\bBW={NUMBER}\s*([KMG]iB)/s",
        section,
        re.MULTILINE,
    )
    bandwidth_value = number_or_none(bandwidth.group(1) if bandwidth else None)
    if bandwidth:
        scale = {"KiB": 1 / 1024, "MiB": 1, "GiB": 1024}
        bandwidth_value *= scale[bandwidth.group(2)]

    latency = re.search(
        rf"^\s*lat\s+\((usec|msec)\):.*?\bavg=\s*{NUMBER}",
        section,
        re.MULTILINE,
    )
    latency_value = number_or_none(latency.group(2) if latency else None)
    if latency and latency.group(1) == "msec":
        latency_value *= 1000
    percentile_values = {}
    percentile_section = re.search(
        r"clat percentiles(?:\s+\((usec|msec)\))?:\s*(.*?)(?:^\s*bw\s+\(|\Z)",
        section,
        re.MULTILINE | re.DOTALL,
    )
    if percentile_section:
        for match in re.finditer(
            rf"(\d+(?:\.\d+)?)th=\[\s*{NUMBER}\]", percentile_section.group(2)
        ):
            percentile = float(match.group(1))
            if percentile in PERCENTILES:
                value = float(match.group(2))
                if percentile_section.group(1) == "msec":
                    value *= 1000
                percentile_values[int(percentile)] = value

    return {
        "bandwidth": bandwidth_value,
        "iops": parse_fio_iops(section),
        "latency": latency_value,
        "percentiles": percentile_values,
    }


def fio_bandwidth_mib_per_second(text, operation):
    match = re.search(
        rf"^\s*{operation.upper()}:\s*bw={NUMBER}([KMG]iB)/s",
        text,
        re.MULTILINE,
    )
    if not match:
        return None
    scale = {"KiB": 1 / 1024, "MiB": 1, "GiB": 1024}
    return float(match.group(1)) * scale[match.group(2)]


def parse_io(path, text, scenario, machine, rows):
    backend, _, memory_gb = scenario
    repetition_match = re.search(r"io_rep_(\d+)\.txt$", path.name)
    repetition = int(repetition_match.group(1)) if repetition_match else ""
    processes = re.search(r"Starting\s+(\d+)\s+processes", text)
    concurrency = int(processes.group(1)) if processes else ""
    sections = {"read": [], "write": []}
    for match in re.finditer(
        r"^\s*(read|write): IOPS=.*?"
        r"(?=^\s*(?:read|write): IOPS=|^Run status group|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    ):
        sections[match.group(1)].append(match.group(0))

    group_match = re.search(
        r"^Run status group \d+ \(all jobs\):\s*(.*)\Z",
        text,
        re.MULTILINE | re.DOTALL,
    )
    group_summary = group_match.group(1) if group_match else ""

    for operation, label in (("read", "leitura"), ("write", "escrita")):
        job_metrics = [parse_fio_section(section) for section in sections[operation]]
        bandwidth = fio_bandwidth_mib_per_second(group_summary, operation)
        if bandwidth is None:
            bandwidth = sum(
                metric["bandwidth"] or 0
                for metric in job_metrics
            ) or None
        job_iops = [metric["iops"] for metric in job_metrics if metric["iops"] is not None]
        for metric, value, unit in (
            ("largura_banda", bandwidth, "MiB/s"),
            ("iops", sum(job_iops) if job_iops else None, "IOPS"),
        ):
            add_metric(
                rows,
                machine,
                backend,
                memory_gb,
                "io",
                repetition,
                concurrency,
                f"{label}_{metric}",
                value,
                unit,
            )
        for job_number, metrics in enumerate(job_metrics, start=1):
            job_prefix = f"{label}_job{job_number}_"
            add_metric(
                rows,
                machine,
                backend,
                memory_gb,
                "io",
                repetition,
                concurrency,
                f"{job_prefix}latencia_media",
                metrics["latency"],
                "us",
            )
            add_percentiles(
                rows,
                machine,
                backend,
                memory_gb,
                "io",
                repetition,
                concurrency,
                job_prefix,
                metrics["percentiles"],
                "us",
            )


def parse_redis(path, text, scenario, machine, rows):
    backend, _, memory_gb = scenario
    identity = re.search(r"redis_rep_(\d+)_concurrency_(\d+)\.txt$", path.name)
    repetition = int(identity.group(1)) if identity else ""
    concurrency = int(identity.group(2)) if identity else ""

    for operation in ("SET", "GET"):
        summary = list(
            re.finditer(
                rf"^\s*{operation}:\s*{NUMBER}\s+requests per second"
                rf"(?:,\s*p50={NUMBER}\s*msec)?",
                text,
                re.MULTILINE,
            )
        )
        throughput = float(summary[-1].group(1)) if summary else None
        p50 = number_or_none(summary[-1].group(2)) if summary else None

        progress = list(
            re.finditer(
                rf"^\s*{operation}:\s*rps={NUMBER}.*?"
                rf"avg_msec={NUMBER}\s+\(overall:\s*{NUMBER}\)",
                text,
                re.MULTILINE,
            )
        )
        if throughput is None and progress:
            throughput = float(progress[-1].group(1))
        average_latency = float(progress[-1].group(3)) if progress else None

        add_metric(
            rows,
            machine,
            backend,
            memory_gb,
            "redis",
            repetition,
            concurrency,
            f"{operation}_requisicoes_por_segundo",
            throughput,
            "requisicoes/s",
        )
        add_metric(
            rows,
            machine,
            backend,
            memory_gb,
            "redis",
            repetition,
            concurrency,
            f"{operation}_latencia_media",
            average_latency,
            "ms",
        )
        add_percentiles(
            rows,
            machine,
            backend,
            memory_gb,
            "redis",
            repetition,
            concurrency,
            f"{operation}_",
            {50: p50} if p50 is not None else {},
            "ms",
        )


def add_supplemental_metric(
    rows,
    machine,
    backend,
    workload,
    repetition,
    containers,
    concurrency,
    container_instance,
    metric,
    value,
    unit,
    *,
    timestamp="",
    phase="medicao",
):
    rows.append(
        {
            "maquina": machine,
            "backend": backend,
            "memoria_gb": 4,
            "workload": workload,
            "repeticao": repetition,
            "containers": containers,
            "concorrencia": concurrency,
            "instancia_container": container_instance,
            "operacao_ou_metrica": metric,
            "valor": "" if value is None else value,
            "unidade": unit,
            "timestamp": timestamp,
            "fase": phase,
        }
    )


def parse_fio_json(path, text, context, rows):
    machine, backend, repetition, containers, concurrency, container_instance = context
    result = json.loads(text)
    jobs = result.get("jobs", [])
    if not jobs:
        raise ValueError(f"Nenhum job fio encontrado em {path}")

    for operation, label in (("read", "leitura"), ("write", "escrita")):
        measurements = [job.get(operation, {}) for job in jobs]
        bandwidth = sum(
            metric.get("bw_bytes", metric.get("bw", 0) * 1024) or 0
            for metric in measurements
        ) / (1024 * 1024)
        iops = sum(metric.get("iops", 0) or 0 for metric in measurements)
        total_ios = sum(metric.get("total_ios", 0) or 0 for metric in measurements)
        latency_mean = (
            sum(
                (metric.get("clat_ns", {}).get("mean", 0) or 0)
                * (metric.get("total_ios", 0) or 0)
                for metric in measurements
            )
            / total_ios
            / 1000
            if total_ios
            else None
        )
        for metric, value, unit in (
            ("largura_banda", bandwidth, "MiB/s"),
            ("iops", iops, "IOPS"),
            ("latencia_media", latency_mean, "us"),
        ):
            add_supplemental_metric(
                rows,
                machine,
                backend,
                "io",
                repetition,
                containers,
                concurrency,
                container_instance,
                f"{label}_{metric}",
                value,
                unit,
            )

        if len(measurements) == 1:
            percentiles = measurements[0].get("clat_ns", {}).get("percentile", {})
            for percentile in PERCENTILES:
                value = percentiles.get(f"{percentile:.6f}")
                add_supplemental_metric(
                    rows,
                    machine,
                    backend,
                    "io",
                    repetition,
                    containers,
                    concurrency,
                    container_instance,
                    f"{label}_p{percentile}",
                    value / 1000 if value is not None else None,
                    "us",
                )


def parse_redis_csv(path, text, context, rows):
    machine, backend, repetition, containers, concurrency, container_instance = context
    for record in csv.DictReader(text.splitlines()):
        operation = record["test"].upper()
        for field, metric, unit in (
            ("rps", "requisicoes_por_segundo", "requisicoes/s"),
            ("avg_latency_ms", "latencia_media", "ms"),
            ("min_latency_ms", "latencia_min", "ms"),
            ("p50_latency_ms", "p50", "ms"),
            ("p95_latency_ms", "p95", "ms"),
            ("p99_latency_ms", "p99", "ms"),
            ("max_latency_ms", "latencia_max", "ms"),
        ):
            value = record.get(field)
            add_supplemental_metric(
                rows,
                machine,
                backend,
                "redis",
                repetition,
                containers,
                concurrency,
                container_instance,
                f"{operation}_{metric}",
                number_or_none(value) if value else None,
                unit,
            )


def parse_redis_memory_log(text, context, rows):
    machine, backend, repetition, containers, concurrency, instance = context
    counts = {
        "number_of_cached_scripts",
        "number_of_functions",
        "number_of_libraries",
        "active_defrag_running",
        "lazyfree_pending_objects",
        "lazyfreed_objects",
    }
    for line in text.splitlines():
        if ":" not in line:
            continue
        metric, raw_value = line.split(":", 1)
        if metric.endswith("_human") or not re.fullmatch(NUMBER, raw_value.strip()):
            continue
        if metric.endswith("_perc"):
            unit = "%"
        elif metric.endswith("_ratio"):
            unit = "ratio"
        elif metric in counts:
            unit = "count"
        else:
            unit = "bytes"
        add_supplemental_metric(
            rows,
            machine,
            backend,
            "redis",
            repetition,
            containers,
            concurrency,
            instance,
            f"redis_info_{metric}",
            float(raw_value),
            unit,
            phase="pos_benchmark",
        )


SUPPLEMENTAL_PATTERNS = {
    "cpu": re.compile(
        r"cpu_rep_(\d+)_cont_(\d+)_threads_(\d+)_ct(\d+)\.txt$"
    ),
    "memoria": re.compile(
        r"memoria_rep_(\d+)_cont_(\d+)_threads_(\d+)_ct(\d+)\.txt$"
    ),
    "io": re.compile(
        r"io_rep_(\d+)_cont_(\d+)_jobs_(\d+)_ct(\d+)\.json$"
    ),
    "redis": re.compile(
        r"redis_rep_(\d+)_cont_(\d+)_clientes_(\d+)_ct(\d+)\.csv$"
    ),
}
SUPPLEMENTAL_REDIS_MEMORY_PATTERN = re.compile(
    r"redis_rep_(\d+)_cont_(\d+)_clientes_(\d+)_srv(\d+)_memoria\.txt$"
)


def collect_supplemental_rows():
    rows = []
    for machine, backend, directory_prefix in SUPPLEMENTAL_SCENARIOS:
        platform_dir = "Docker VMM" if backend == "Docker VMM" else "WSL2"
        results_dir = (
            ROOT / "resultados_preliminares" / machine / platform_dir
        )
        for workload, pattern in SUPPLEMENTAL_PATTERNS.items():
            folder = results_dir / f"{directory_prefix}_{workload}"
            summary_path = folder / "resumo_execucoes.csv"
            if not summary_path.is_file():
                raise FileNotFoundError(
                    f"Arquivo de resumo não encontrado: {summary_path}"
                )

            with summary_path.open(
                encoding="utf-8-sig", newline=""
            ) as summary_file:
                summaries = list(csv.DictReader(summary_file))
            if len(summaries) != len(EXPECTED_SUPPLEMENTAL_EXECUTIONS):
                raise ValueError(
                    f"Esperadas {len(EXPECTED_SUPPLEMENTAL_EXECUTIONS)} "
                    f"execuções em {summary_path}; "
                    f"encontradas {len(summaries)}"
                )

            summaries_by_key = {}
            for summary in summaries:
                key = (
                    int(summary["Repeticao"]),
                    int(summary["Containers"]),
                    int(summary["Concorrencia"]),
                )
                if key in summaries_by_key:
                    raise ValueError(
                        f"Execução duplicada em {summary_path}: {key}"
                    )
                summaries_by_key[key] = summary
            if set(summaries_by_key) != EXPECTED_SUPPLEMENTAL_EXECUTIONS:
                missing = sorted(
                    EXPECTED_SUPPLEMENTAL_EXECUTIONS - set(summaries_by_key)
                )
                unexpected = sorted(
                    set(summaries_by_key) - EXPECTED_SUPPLEMENTAL_EXECUTIONS
                )
                raise ValueError(
                    f"Configurações inesperadas em {summary_path}: "
                    f"faltando {missing}; extras {unexpected}"
                )

            output_files = {}
            host_files = {}
            redis_memory_files = {}
            for path in folder.iterdir():
                match = pattern.fullmatch(path.name)
                if match:
                    repetition, containers, concurrency, instance = map(
                        int, match.groups()
                    )
                    key = (repetition, containers, concurrency)
                    output_files.setdefault(key, {})[instance] = path
                elif workload == "redis" and path.name.endswith(
                    "_memoria.txt"
                ):
                    match = SUPPLEMENTAL_REDIS_MEMORY_PATTERN.fullmatch(
                        path.name
                    )
                    if match:
                        repetition, containers, concurrency, server = map(
                            int, match.groups()
                        )
                        key = (repetition, containers, concurrency)
                        redis_memory_files.setdefault(key, {})[server] = path
                elif path.name.endswith("_host.csv"):
                    base_name = path.name[: -len("_host.csv")]
                    match = re.search(
                        r"_rep_(\d+)_cont_(\d+)_.*?(\d+)$", base_name
                    )
                    if match:
                        repetition, containers, concurrency = map(
                            int, match.groups()
                        )
                        host_files[(repetition, containers, concurrency)] = path

            if set(output_files) != set(summaries_by_key):
                raise ValueError(
                    f"Configurações de logs não correspondem ao resumo em {folder}"
                )
            if set(host_files) != set(summaries_by_key):
                raise ValueError(
                    f"Telemetria do host incompleta em {folder}: "
                    f"esperadas {len(summaries_by_key)}, "
                    f"encontradas {len(host_files)}"
                )
            if workload == "redis" and set(redis_memory_files) != set(
                summaries_by_key
            ):
                raise ValueError(
                    f"Logs de memória Redis incompletos em {folder}"
                )

            for key, summary in sorted(summaries_by_key.items()):
                repetition, containers, concurrency = key
                instances = output_files[key]
                if set(instances) != set(range(1, containers + 1)):
                    raise ValueError(
                        f"Logs por container incompletos em {folder} para {key}"
                    )
                if workload == "redis" and set(
                    redis_memory_files[key]
                ) != set(range(1, containers + 1)):
                    raise ValueError(
                        f"Logs de memória Redis incompletos em {folder} "
                        f"para {key}"
                    )

                for instance, path in sorted(instances.items()):
                    context = (
                        machine,
                        backend,
                        repetition,
                        containers,
                        concurrency,
                        instance,
                    )
                    if workload in ("cpu", "memoria"):
                        parsed_rows = []
                        parser = parse_cpu if workload == "cpu" else parse_memory
                        parser(
                            path,
                            read_log(path),
                            (backend, directory_prefix, "4"),
                            machine,
                            parsed_rows,
                        )
                        for parsed in parsed_rows:
                            add_supplemental_metric(
                                rows,
                                machine,
                                backend,
                                workload,
                                repetition,
                                containers,
                                concurrency,
                                instance,
                                parsed["operacao_ou_metrica"],
                                parsed["valor"],
                                parsed["unidade"],
                            )
                    elif workload == "io":
                        parse_fio_json(
                            path,
                            path.read_text(encoding="utf-8"),
                            context,
                            rows,
                        )
                    else:
                        parse_redis_csv(path, read_log(path), context, rows)
                        memory_path = redis_memory_files[key].get(instance)
                        if memory_path is None:
                            raise ValueError(
                                f"Log de memória Redis ausente em {folder} "
                                f"para execução {key}, servidor {instance}"
                            )
                        parse_redis_memory_log(
                            read_log(memory_path), context, rows
                        )

                summary_timestamp = datetime.strptime(
                    summary["Timestamp"], "%Y-%m-%d %H:%M:%S"
                )
                for metric, value in (
                    ("tempo_inicio_container_s", float(summary["InicioSeg"])),
                    ("duracao_total_s", float(summary["TotalSeg"])),
                ):
                    add_supplemental_metric(
                        rows,
                        machine,
                        backend,
                        workload,
                        repetition,
                        containers,
                        concurrency,
                        "",
                        metric,
                        value,
                        "s",
                        timestamp=summary_timestamp.isoformat(sep=" "),
                        phase="resumo",
                    )

                host_path = host_files[key]
                with host_path.open(
                    encoding="utf-8-sig", newline=""
                ) as host_file:
                    samples = list(csv.DictReader(host_file))
                if not samples:
                    if workload == "memoria":
                        continue
                    raise ValueError(
                        f"Nenhuma amostra de telemetria em {host_path}"
                    )
                sample_times = [
                    datetime.strptime(
                        sample["Timestamp"], "%Y-%m-%d %H:%M:%S.%f"
                    )
                    for sample in samples
                ]
                execution_start = max(
                    min(sample_times) + timedelta(seconds=3),
                    summary_timestamp
                    - timedelta(seconds=float(summary["TotalSeg"])),
                )
                execution_end = min(
                    max(sample_times) - timedelta(seconds=2),
                    summary_timestamp,
                )
                for sample, sample_time in zip(samples, sample_times):
                    if sample_time < execution_start:
                        phase = "antes"
                    elif sample_time <= execution_end:
                        phase = "execucao"
                    else:
                        phase = "depois"
                    for field, unit in (
                        ("HostCpuPct", "%"),
                        ("HostMemUsadaMB", "MB"),
                        ("HostMemUsadaPct", "%"),
                        ("BackendMemMB", "MB"),
                        ("BackendCpuSeg", "s acumulados"),
                    ):
                        add_supplemental_metric(
                            rows,
                            machine,
                            backend,
                            workload,
                            repetition,
                            containers,
                            concurrency,
                            "",
                            field,
                            number_or_none(sample[field]),
                            unit,
                            timestamp=sample_time.isoformat(sep=" "),
                            phase=phase,
                        )
    return rows


PARSERS = {
    "cpu": parse_cpu,
    "memoria": parse_memory,
    "io": parse_io,
    "redis": parse_redis,
}


def numeric_sort_key(path):
    return tuple(int(value) for value in re.findall(r"\d+", path.stem))


def collect_rows(machine):
    rows = []
    processed = 0
    results_dir = ROOT / "resultados_preliminares" / machine
    for scenario in SCENARIOS_BY_MACHINE[machine]:
        backend, directory_prefix, _ = scenario
        for workload in WORKLOADS:
            platform_dir = "Docker VMM" if backend == "Docker VMM" else "WSL2"
            platform_path = results_dir / platform_dir
            if machine == "PC_16gb" and backend == "WSL2":
                folder_pattern = re.compile(
                    rf"{re.escape(directory_prefix)}_(\d+)gb_{re.escape(workload)}"
                )
                folders = []
                for folder in platform_path.glob(
                    f"{directory_prefix}_*gb_{workload}"
                ):
                    match = folder_pattern.fullmatch(folder.name)
                    if folder.is_dir() and match and match.group(1) == "4":
                        folders.append((folder, match.group(1)))
                folders.sort(key=lambda item: (item[1] != "4", int(item[1])))
                if not folders:
                    raise FileNotFoundError(
                        f"Nenhuma pasta {directory_prefix}_*gb_{workload} "
                        f"encontrada em {platform_path}"
                    )
            elif (
                machine == "PC_16gb"
                and backend == "Docker VMM"
                and scenario[2] == "2"
            ):
                folder_name = f"{directory_prefix}_{workload}"
                candidates = (
                    results_dir / folder_name,
                    platform_path / folder_name,
                )
                folders = [folder for folder in candidates if folder.is_dir()]
                if len(folders) > 1:
                    raise ValueError(
                        f"Múltiplas pastas para {directory_prefix}_{workload}: "
                        + ", ".join(str(folder) for folder in folders)
                    )
                if not folders:
                    raise FileNotFoundError(
                        f"Nenhuma pasta {folder_name} encontrada em "
                        f"{results_dir} ou {platform_path}"
                    )
                folders = [(folders[0], scenario[2])]
            else:
                folders = [
                    (
                        platform_path / f"{directory_prefix}_{workload}",
                        scenario[2],
                    )
                ]

            expected = 10 if workload == "io" else 40
            for folder, memory_gb in folders:
                files = sorted(folder.glob("*.txt"), key=numeric_sort_key)
                if len(files) != expected:
                    raise ValueError(
                        f"Esperados {expected} logs em {folder}; "
                        f"encontrados {len(files)}"
                    )
                folder_scenario = (backend, directory_prefix, memory_gb)
                for path in files:
                    text = read_log(path)
                    PARSERS[workload](path, text, folder_scenario, machine, rows)
                    processed += 1
    return rows, processed


def main():
    parser = argparse.ArgumentParser(
        description="Converte logs de benchmark de PC_8gb ou PC_16gb para CSV."
    )
    parser.add_argument(
        "maquina",
        choices=tuple(SCENARIOS_BY_MACHINE),
        nargs="?",
        default="PC_16gb",
    )
    parser.add_argument(
        "--suplementar",
        "--multicontainer",
        dest="multicontainer",
        action="store_true",
        help="Gera o CSV atual de 4 GB para os dois PCs, backends e números de containers.",
    )
    args = parser.parse_args()
    machine = args.maquina
    results_dir = ROOT / "resultados_preliminares" / machine
    if args.multicontainer:
        supplemental_rows = collect_supplemental_rows()
        supplemental_path = (
            ROOT / "resultados_preliminares" / SUPPLEMENTAL_CSV_NAME
        )
        with supplemental_path.open(
            "w", newline="", encoding="utf-8-sig"
        ) as csv_file:
            writer = csv.DictWriter(
                csv_file, fieldnames=SUPPLEMENTAL_FIELDS
            )
            writer.writeheader()
            writer.writerows(supplemental_rows)
        print(f"Linhas geradas: {len(supplemental_rows)}")
        print(f"CSV gerado: {supplemental_path}")
        return

    output_path = results_dir / OUTPUT_NAMES[machine]
    rows, processed = collect_rows(machine)
    with output_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Arquivos de log processados: {processed}")
    print(f"Linhas geradas: {len(rows)}")
    print(f"CSV gerado: {output_path}")


if __name__ == "__main__":
    main()
