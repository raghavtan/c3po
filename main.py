import click
import uvicorn

@click.group()
def cli():
    pass

@cli.command()
def bot():
    """Starts the C3PO bot server."""
    uvicorn.run("c3po.bot.app:app", host="0.0.0.0", port=8000, reload=True)

@cli.command()
def dispatcher():
    """Runs the C3PO ingester dispatcher."""
    from c3po.ingester import dispatcher
    dispatcher.run()

@cli.command()
def worker():
    """Runs a C3PO ingester worker."""
    from c3po.ingester import worker
    worker.run()

@cli.command()
def builder():
    """Runs the C3PO ingester builder."""
    from c3po.ingester import builder
    builder.run()

if __name__ == "__main__":
    cli()