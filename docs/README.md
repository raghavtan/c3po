# C3PO: Your Friendly Support Droid

C3PO is a Slack bot designed to answer support questions and assist your team by leveraging a knowledge base built from your existing documentation and communication channels.

This documentation is divided into the following sections:

*   **[Architecture](architecture.md):** A deep dive into the system's architecture and design choices.
*   **[User Guide](user_guide.md):** A guide for end-users on how to interact with the bot.
*   **[Maintainer Guide](maintainer_guide.md):** A guide for developers and maintainers of the project.

## Project Overview

This project is a Slack c3po, codenamed "c3po". It's a Python-based application that uses a Retrieval Augmented Generation (RAG) architecture to answer questions. The bot is designed to be integrated into a Slack workspace, where it can be mentioned in channels or direct messages.

The core of the project is a FastAPI application that serves as the Slack bot. When a user asks a question, the bot retrieves relevant information from a knowledge base, uses a re-ranker to improve the relevance of the retrieved results, and then uses a large language model to generate an answer. The knowledge base is built by ingesting documents from various sources, including Confluence, GitHub, Stack Overflow, and Slack.

The project uses the following key technologies:

*   **FastAPI:** For the web application.
*   **Slack SDK:** For interacting with the Slack API.
*   **Sentence Transformers:** For embedding text and calculating semantic similarity.
*   **FAISS:** For efficient similarity search over large-scale vector data.
*   **PostgreSQL:** For storing metadata about the ingested documents.
*   **Redis:** For caching thread history and as a work queue for ingestion.
*   **Docker:** For containerizing the application and its dependencies.
*   **Kubernetes (via Helm):** For deploying and managing the application in a containerized environment.