from uuid import uuid4

import gradio as gr
from langgraph.types import Command

from workflow import build_workflow

workflow = build_workflow()


def config_for(thread_id):
    return {"configurable": {"thread_id": thread_id}}


async def start_request(message, mode, pending_thread):
    if pending_thread:
        raise gr.Error("Approve or reject the current draft first.")

    if not message.strip():
        raise gr.Error("Enter a policy question or describe an IT issue.")

    thread_id = uuid4().hex
    result = await workflow.ainvoke(
        {
            "message": message.strip(),
            "mode": mode,
            "ticket_id": thread_id,
        },
        config=config_for(thread_id),
    )

    if result.get("__interrupt__"):
        draft = result["__interrupt__"][0].value["draft"]
        return "Review the ticket before submitting.", "", draft, "\n".join(
            result["trace"]
        ), thread_id

    return result["answer"], result["evidence"], "", "\n".join(
        result["trace"]
    ), None


async def decide(pending_thread, approved):
    if not pending_thread:
        raise gr.Error("There is no ticket waiting for approval.")

    result = await workflow.ainvoke(
        Command(resume=approved),
        config=config_for(pending_thread),
    )
    return result["answer"], "", "", "\n".join(result["trace"]), None


async def approve_ticket(pending_thread):
    return await decide(pending_thread, True)


async def reject_ticket(pending_thread):
    return await decide(pending_thread, False)


with gr.Blocks(title="IT Helpdesk Copilot") as demo:
    gr.Markdown("# IT Helpdesk Copilot")
    mode = gr.Radio(
        choices=[
            ("Ask a policy question", "policy"),
            ("Draft a support ticket", "ticket"),
        ],
        value="policy",
        label="What do you want to do?",
    )
    message = gr.Textbox(label="Question or issue", lines=3)
    run = gr.Button("Run")

    answer = gr.Markdown()
    evidence = gr.Textbox(label="Retrieved policy passages", lines=8)
    draft = gr.Textbox(label="Ticket draft for review", interactive=False)

    with gr.Row():
        approve = gr.Button("Approve ticket")
        reject = gr.Button("Reject ticket")

    trace = gr.Textbox(label="Workflow steps", lines=4, interactive=False)
    pending_thread = gr.State(None)

    outputs = [answer, evidence, draft, trace, pending_thread]
    run.click(start_request, [message, mode, pending_thread], outputs)
    approve.click(approve_ticket, [pending_thread], outputs)
    reject.click(reject_ticket, [pending_thread], outputs)


if __name__ == "__main__":
    demo.launch()