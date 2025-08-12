# Architecture

The C3PO is designed with a modular and scalable architecture, leveraging modern technologies to provide a robust and efficient solution for automated support.

## System Components

The system is composed of two main services:

1.  **API Service (`app`):** A FastAPI application that serves as the Slack bot. It handles user interactions, processes requests, and generates responses.
2.  **Ingester Services:** A set of components responsible for keeping the knowledge base up-to-date.

These services communicate through a shared PostgreSQL database, a Redis queue, and a FAISS index.

### API Service

The API service is a stateless FastAPI application that can be scaled horizontally to handle a high volume of requests. It exposes two main endpoints:

*   `/slack/events`: Handles incoming events from Slack, such as mentions and direct messages.
*   `/slack/actions`: Handles interactive components from Slack, such as button clicks.

When the API service receives a request, it goes through the following steps:

1.  **Retrieval:** The retriever module uses a FAISS index to find the most relevant documents from the knowledge base based on the user's query.
2.  **Re-ranking:** The re-ranker module uses a more powerful model to re-rank the retrieved documents and improve their relevance.
3.  **Generation:** The generator module uses a large language model to generate a response based on the user's query and the retrieved documents.
4.  **Response:** The API service sends the generated response back to the user in Slack.

### Ingester Services (Scalable Architecture)

The ingester now uses a distributed architecture with a dispatcher, workers, and a builder. This design allows for parallel processing and faster knowledge base updates.

*   **Dispatcher:** A cron job that periodically discovers new or updated documents from various sources (Confluence, GitHub, Stack Overflow for Teams, Slack) and pushes them as jobs to a Redis queue.
*   **Workers:** Multiple instances (deployments) that pull jobs from the Redis queue. For each job, they fetch the document content, split it into smaller chunks, generate embeddings for each chunk, and store them in the PostgreSQL database. They also save the embeddings to a temporary shared location for the builder.
*   **Builder:** A cron job that periodically collects all temporary embeddings, builds a new FAISS index from them, and atomically swaps it with the main FAISS index, making the new data searchable by the API service.

## Data Stores

The system uses three main data stores:

*   **PostgreSQL:** A relational database used to store metadata about the ingested documents, such as their source, ID, and text.
*   **FAISS:** A library for efficient similarity search over large-scale vector data. It is used to store the embeddings of the document chunks and to quickly find the most similar documents to a user's query.
*   **Redis:** An in-memory data store used for caching Slack thread history to provide conversational context, and now also serves as a work queue for the ingester services.

## Model Pipeline

The system uses a pipeline of models to process user requests and generate responses:

1.  **Embedding Model:** A sentence transformer model is used to generate embeddings for the document chunks and the user's query. These embeddings are used to calculate the semantic similarity between the query and the documents.
2.  **Re-ranking Model:** A cross-encoder model is used to re-rank the retrieved documents and improve their relevance. This model is more powerful than the embedding model, but it is also slower. Therefore, it is only used on a small number of candidate documents.
3.  **Generator Model:** A large language model is used to generate a response based on the user's query and the retrieved documents. This model is capable of generating human-like text and can be fine-tuned for specific tasks.

The model pipeline is designed to be modular and extensible. You can easily swap out any of the models with a different one by modifying the `app/models.py` file.

## Deployment

The system is designed to be deployed in a containerized environment using Docker and Kubernetes. The `helm-chart` directory contains a Helm chart that can be used to deploy the system to a Kubernetes cluster.

The Helm chart will create the following resources:

*   **Redis StatefulSet:** For persistent Redis service.
*   **PostgreSQL StatefulSet:** For persistent PostgreSQL service.
*   A Deployment for the API service.
*   A CronJob for the dispatcher service.
*   Deployments for the ingester worker services.
*   A CronJob for the builder service.
*   A PersistentVolumeClaim for the FAISS index (shared by workers, builder, and API).
*   Services to expose the API, Redis, and PostgreSQL services.

This architecture ensures that the system is scalable, resilient, and easy to manage.