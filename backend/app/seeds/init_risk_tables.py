"""
Script per creare le nuove tabelle del Knowledge Graph e popolarle con i seed.
Eseguire con: python -m app.seeds.init_risk_tables
"""

import asyncio
from app.database import create_tables
from app.seeds.risk_library_seed import seed_risk_library


async def main():
    print("=" * 60)
    print("Initializing Risk Library Tables")
    print("=" * 60)

    # 1. Create tables (SQLAlchemy will skip existing ones)
    print("\n1. Creating database tables...")
    await create_tables()
    print("   Tables created/verified.")

    # 2. Seed the risk library
    print("\n2. Seeding risk library data...")
    await seed_risk_library()

    print("\n" + "=" * 60)
    print("Initialization complete!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
