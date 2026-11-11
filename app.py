import os
import uvicorn
import gradio as gr
from api.main import app

with gr.Blocks(title="PharmAI Backend API") as demo:
    gr.Markdown("# 💊 PharmAI — Backend API is Active")
    gr.Markdown(
        "Welcome to the PharmAI API backend space running on 16 GB RAM.\n\n"
        "- 📖 **Swagger API Docs**: [Open /docs](/docs)\n"
        "- 🩺 **API Health**: [Open /health](/health)\n\n"
        "All FastAPI endpoints are active for the React frontend."
    )

# Mount Gradio interface at root so the Hugging Face Space displays nicely
app = gr.mount_gradio_app(app, demo, path="/")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
