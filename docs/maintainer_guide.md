# Maintainer Guide

This guide provides information for developers and maintainers of the C3PO.

## Development Environment

To set up a local development environment, you will need to have the following installed:

*   Python 3.8+
*   Docker
*   Docker Compose

Once you have installed the prerequisites, you can follow these steps to set up the development environment:

1.  **Clone the repository:**

    ```bash
    git clone <repository-url>
    cd c3po
    ```

2.  **Create a virtual environment:**

    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install the dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

4.  **Set up the environment variables:**

    Create a `.env` file in the root of the project and add the following environment variables:

    ```
    PG_DSN=postgresql://user:password@localhost:5432/c3po
    REDIS_URL=redis://localhost:6379/0
    SLACK_BOT_TOKEN=<your-slack-bot-token>
    SLACK_SIGNING_SECRET=<your-slack-signing-secret>
    MODEL_PROVIDER=gemini
    GEMINI_API_KEY=<your-gemini-api-key>
    # For GitHub ingestion (optional)
    GITHUB_TOKEN=<your-github-token>
    GITHUB_ORGS=<comma-separated-orgs> # e.g., myorg,anotherorg
    GITHUB_REPOS=<comma-separated-repos> # e.g., myorg/repo1,myorg/repo2
    # For Confluence ingestion (optional)
    CONFLUENCE_BASE=<confluence-base-url>
    CONFLUENCE_API_TOKEN=<confluence-api-token>
    CONFLUENCE_USER=<confluence-user-email>
    # For Stack Overflow ingestion (optional)
    STACKOVERFLOW_API_BASE=<stackoverflow-api-base-url>
    STACKOVERFLOW_KEY=<stackoverflow-key>
    STACKOVERFLOW_TOKEN=<stackoverflow-token>
    ```

5.  **Start the services:**

    ```bash
    docker-compose up -d
    ```

    This will start the PostgreSQL and Redis services.

6.  **Run the application:**

    ```bash
    uvicorn app.app:app --reload
    ```

## Running the Ingester (Scalable Architecture)

The ingester now uses a distributed architecture with a dispatcher, workers, and a builder.

*   **Dispatcher:** Discovers documents from sources and pushes them to a Redis queue.
*   **Workers:** Pulls jobs from the Redis queue, processes documents (chunks, embeds), and stores embeddings temporarily.
*   **Builder:** Periodically collects temporary embeddings, builds the FAISS index, and performs an atomic swap.

To run these components locally (for development/testing):

1.  **Ensure Redis and PostgreSQL are running** (e.g., via `docker-compose up -d`).
2.  **Run the Dispatcher:**

    ```bash
    python c3po/ingester/dispatcher.py
    ```

3.  **Run the Worker(s):** You can run multiple instances in separate terminals.

    ```bash
    python c3po/ingester/worker.py
    ```

4.  **Run the Builder:**

    ```bash
    python c3po/ingester/builder.py
    ```

## Adding a New Data Source

To add a new data source, you will need to create a new connector function in the `ingester/connectors.py` file. The connector function should be a generator that yields tuples of `(doc_id, text, metadata)`.

Once you have created the connector function, the dispatcher will automatically pick it up.

## Switching Model Providers

The application is designed to be modular and allows you to easily switch between different language model providers. To switch to a different provider, you will need to do the following:

1.  **Update the `MODEL_PROVIDER` environment variable:** Set the `MODEL_PROVIDER` environment variable to the name of the provider you want to use (e.g., `openai`, `huggingface`).

2.  **Implement the provider in `app/models.py`:** If the provider is not already implemented, you will need to add a new class for it in the `app/models.py` file. The class should inherit from the `GenerativeModel` class and implement the `generate`, `embed`, and `rerank` methods.

3.  **Update the `get_model` function:** Add a new case to the `get_model` function in the `app/models.py` file to return an instance of your new provider class.

## Deployment

The application is deployed using Helm. The Helm chart is located in the `helm-chart` directory.

To deploy the application, you will need to have a Kubernetes cluster and the `helm` command-line tool installed.

**Key changes in the Helm chart:**

*   **Redis and PostgreSQL StatefulSets:** The chart now deploys Redis and PostgreSQL as StatefulSets with persistent storage.
*   **Ingester Components:** The ingester is now deployed as separate components:
    *   A `dispatcher` CronJob.
    *   `worker` Deployments (scalable).
    *   A `builder` CronJob.

Before deploying, you will need to configure the `helm-chart/values.yaml` file with the appropriate values for your environment, especially:

*   `postgresql.password`: Set a strong password for PostgreSQL.
*   `image.repository` and `ingesterImage.repository`: Update with your Docker image registry.
*   `dispatcher.schedule`, `worker.replicaCount`, `builder.schedule`: Adjust schedules and worker replicas as needed.

Once you have configured the `values.yaml` file, you can deploy the application by running the following command:

```bash
helm install c3po ./helm-chart
```

### Building Docker Images

After making changes to the code, you will need to build and push new Docker images for the `api` and `ingester` components. The `Makefile` might contain commands for this, or you can use standard `docker build` and `docker push` commands.

For example, for the ingester:

```bash
cd c3po/ingester
docker build -t your-registry/c3po-ingester:latest .
docker push your-registry/c3po-ingester:latest
```

And for the API:

```bash
cd c3po/bot
docker build -t your-registry/c3po-api:latest .
docker push your-registry/c3po-api:latest
```