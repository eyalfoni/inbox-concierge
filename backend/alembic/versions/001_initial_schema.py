"""Initial schema

Revision ID: 001
Revises:
Create Date: 2024-01-01

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users table
    op.create_table(
        'users',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('name', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('last_login', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email')
    )

    # OAuth tokens table
    op.create_table(
        'oauth_tokens',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('access_token', sa.Text(), nullable=False),
        sa.Column('refresh_token', sa.Text(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('user_id')
    )

    # Buckets table
    op.create_table(
        'buckets',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=True),  # NULL for system defaults
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('is_default', sa.Boolean(), default=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # Bucket settings table
    op.create_table(
        'bucket_settings',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('bucket_id', sa.BigInteger(), nullable=False),
        sa.Column('is_enabled', sa.Boolean(), default=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['bucket_id'], ['buckets.id']),
        sa.PrimaryKeyConstraint('user_id', 'bucket_id')
    )

    # Classifications table
    op.create_table(
        'classifications',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('thread_id', sa.String(255), nullable=False),
        sa.Column('bucket_id', sa.BigInteger(), nullable=False),
        sa.Column('classified_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['bucket_id'], ['buckets.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'thread_id', name='uq_user_thread')
    )

    # Email cache table
    op.create_table(
        'email_cache',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('thread_id', sa.String(255), nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('subject', sa.String(500), nullable=True),
        sa.Column('snippet', sa.Text(), nullable=True),
        sa.Column('sender_email', sa.String(255), nullable=True),
        sa.Column('sender_name', sa.String(255), nullable=True),
        sa.Column('received_at', sa.DateTime(), nullable=True),
        sa.Column('cached_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('thread_id')
    )

    # Seed default buckets
    op.execute("""
        INSERT INTO buckets (name, description, is_default, created_at) VALUES
        ('Important', 'Requires action, from key contacts, urgent', true, NOW()),
        ('Can Wait', 'Informational, low priority, can address later', true, NOW()),
        ('Newsletter', 'Marketing, subscriptions, promotional', true, NOW()),
        ('Auto-archive', 'Automated notifications, receipts, no action needed', true, NOW())
    """)


def downgrade() -> None:
    op.drop_table('email_cache')
    op.drop_table('classifications')
    op.drop_table('bucket_settings')
    op.drop_table('buckets')
    op.drop_table('oauth_tokens')
    op.drop_table('users')
