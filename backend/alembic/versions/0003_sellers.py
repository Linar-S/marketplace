"""Seller shops and product presentation fields.

Revision ID: 0003_sellers
Revises: 0002_payments
Create Date: 2026-12-04

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_sellers"
down_revision: Union[str, None] = "0002_payments"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "shops",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index("ix_shops_slug", "shops", ["slug"], unique=True)
    op.create_index("ix_shops_user_id", "shops", ["user_id"])

    with op.batch_alter_table("products") as batch:
        batch.add_column(sa.Column("shop_id", sa.Integer(), nullable=True))
        batch.add_column(
            sa.Column("images", sa.JSON(), nullable=False, server_default=sa.text("'[]'"))
        )
        batch.add_column(
            sa.Column(
                "rating_average",
                sa.Numeric(3, 2),
                nullable=False,
                server_default="0",
            )
        )
        batch.add_column(
            sa.Column("rating_count", sa.Integer(), nullable=False, server_default="0")
        )
        batch.create_foreign_key(
            "fk_products_shop_id", "shops", ["shop_id"], ["id"], ondelete="SET NULL"
        )
        batch.create_index("ix_products_shop_id", ["shop_id"])


def downgrade() -> None:
    with op.batch_alter_table("products") as batch:
        batch.drop_index("ix_products_shop_id")
        batch.drop_constraint("fk_products_shop_id", type_="foreignkey")
        batch.drop_column("rating_count")
        batch.drop_column("rating_average")
        batch.drop_column("images")
        batch.drop_column("shop_id")

    op.drop_index("ix_shops_user_id", table_name="shops")
    op.drop_index("ix_shops_slug", table_name="shops")
    op.drop_table("shops")
