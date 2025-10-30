# %%
from spidb import spidb
import pandas as pd

db = spidb.Database(r"data/spi.db")

# %%
records = db.session.query(spidb.Record).all()
df = pd.DataFrame([v.__dict__ for v in records])

df 