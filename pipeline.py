"""
Full Pipeline Orchestrator
Generate architecture → then auto-validate it.
Returns both the generated architecture AND the validation report.
"""

from generator_models import GeneratorInput, GeneratedArchitecture
from generator_engine import ArchitectureGenerator
from models import ArchitectureInput, ValidationReport
from orchestrator import ValidationOrchestrator
from pydantic import BaseModel


class FullPipelineResult(BaseModel):
    architecture: GeneratedArchitecture
    validation: ValidationReport


class PipelineOrchestrator:
    def __init__(self):
        self.generator = ArchitectureGenerator()
        self.validator = ValidationOrchestrator()

    async def run(self, input_data: GeneratorInput) -> FullPipelineResult:
        # Step 1: Generate architecture
        architecture = await self.generator.generate(input_data)

        # Step 2: Feed generated description into validator
        val_input = ArchitectureInput(
            description=architecture.architecture_description,
            expected_users=input_data.expected_users,
            real_time=input_data.real_time,
            high_availability=True if (input_data.expected_users or 0) > 10000 else None,
            global_users=input_data.region == "global",
            architecture_style=architecture.style,
            budget=input_data.budget
        )
        validation = await self.validator.validate(val_input)

        return FullPipelineResult(architecture=architecture, validation=validation)
