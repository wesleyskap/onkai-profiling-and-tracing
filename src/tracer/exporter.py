import json
from typing import Dict


class Exporter:
    def export(self, summary: Dict[str, dict]) -> None:
        raise NotImplementedError


class ConsoleExporter(Exporter):
    """
    Exporta relatórios formatados diretamente para o console.
    """

    def export(self, summary: Dict[str, dict]) -> None:
        print("\n" + "=" * 80)
        print(f"{'ONKAI TRACER - RELATÓRIO DE DESEMPENHO E LATÊNCIA':^80}")
        print("=" * 80)
        print(f"{'Função':<30} | {'Chamadas':<8} | {'Erros':<6} | {'Média (ms)':<10} | {'p95 (ms)':<10}")
        print("-" * 80)
        for func_name, data in summary.items():
            print(
                f"{func_name:<30} | {data['calls']:<8} | {data['errors']:<6} | {data['avg_ms']:<10} | {data['p95_ms']:<10}"
            )
        print("=" * 80 + "\n")


class JSONExporter(Exporter):
    """
    Exporta relatórios em formato JSON em um arquivo.
    """

    def __init__(self, filepath: str = "tracer_report.json"):
        self.filepath = filepath

    def export(self, summary: Dict[str, dict]) -> None:
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
