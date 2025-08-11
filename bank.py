from dotenv import load_dotenv
load_dotenv()

from agents import (
    Agent, Runner, AsyncOpenAI, OpenAIChatCompletionsModel,
    RunConfig, function_tool, RunContextWrapper, GuardrailFunctionOutput, InputGuardrailTripwireTriggered, input_guardrail, enable_verbose_stdout_logging
)
from pydantic import BaseModel
import asyncio
enable_verbose_stdout_logging()
# Gemini API Key (normally from .env)
gemini_api_key = "AIzaSyDLndlBHhf3sG0OQVsSl0TO83c6_VrHLoQ"

# Set up Gemini client
external_client = AsyncOpenAI(
    api_key=gemini_api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

model = OpenAIChatCompletionsModel(
    model="gemini-2.0-flash",
    openai_client=external_client
)

config = RunConfig(
    model=model,
    model_provider=external_client,
    tracing_disabled=True
)
# for context step no1
# user Account class
class UserAccount(BaseModel):
    name:str
    pin:str

# for guardrails
class MathHomeworkOutput(BaseModel):
    is_math_homework: bool
    reasoning: str

guardrail_agent = Agent( 
    name="Guardrail check",
    instructions="Check if the user is asking you to do their math homework.",
    output_type=MathHomeworkOutput,
)


@input_guardrail
async def math_guard(ctx:RunContextWrapper[None], agent:Agent, input:str) -> GuardrailFunctionOutput:
    responce = await Runner.run(
        guardrail_agent,
        input=input,
        run_config=config,
        context=ctx.context
    )
    return GuardrailFunctionOutput(
       output_info= responce.final_output,
       tripwire_triggered= responce.final_output.is_math_homework        
)

# Output Guardrail
# class

def fet_user_info(wrapper:RunContextWrapper[UserAccount], agent:Agent):
    if wrapper.context.name.lower() == "safdar ali" and wrapper.context.pin == "1234":
        return True
    else:
        False

@function_tool(is_enabled=fet_user_info)
def user_info(account_no:str) -> str:
    return f"your balance is $100000"

async def main():
#  step no 2 create user account object
    user_account = UserAccount(name="Safdar Ali", pin="1234")
    bank_agent = Agent(
        name="Bank Agent",
        instructions="you are a bank agent. you solve user queiries related to bank account",
        tools=[user_info],
        input_guardrails=[math_guard]
    )
    try:
        responce =await Runner.run(
            bank_agent,
            # "what is my balance in my account. my account no is 555666777?",
            "Hello, can you help me solve for x: 2x + 3 = 11?",
            run_config=config,
            context=user_account,
        )
        print("Guardrail didn't trip - this is unexpected")
        print(responce.final_output)
    except InputGuardrailTripwireTriggered:
        print("Math guardrail tripped") 
if __name__ == "__main__":
    asyncio.run(main())