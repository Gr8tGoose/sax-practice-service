"""add practice session owner

Revision ID: 21af7991561f
Revises: 98feb0d813be
Create Date: 2026-11-30 12:14:44.881052

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '21af7991561f'
down_revision = '98feb0d813be'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('practice_sessions', sa.Column('user_id', sa.Integer(), nullable=True))

    connection = op.get_bind()
    session_count = connection.execute(
        sa.text('SELECT COUNT(*) FROM practice_sessions')
    ).scalar_one()
    if session_count:
        user_ids = connection.execute(sa.text('SELECT id FROM users')).scalars().all()
        if len(user_ids) != 1:
            raise RuntimeError(
                'Legacy sessions need an explicit owner before this migration can continue'
            )
        connection.execute(
            sa.text('UPDATE practice_sessions SET user_id = :user_id'),
            {'user_id': user_ids[0]},
        )

    with op.batch_alter_table('practice_sessions') as batch_op:
        batch_op.alter_column('user_id', existing_type=sa.Integer(), nullable=False)
        batch_op.create_foreign_key(
            'fk_practice_sessions_user_id_users', 'users', ['user_id'], ['id']
        )


def downgrade():
    with op.batch_alter_table('practice_sessions') as batch_op:
        batch_op.drop_constraint('fk_practice_sessions_user_id_users', type_='foreignkey')
        batch_op.drop_column('user_id')
