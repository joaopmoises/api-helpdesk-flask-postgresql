from flask import Flask, request
from db import conectar

app = Flask(__name__)


@app.route("/")
def inicio():
    return {
        "mensagem": "API Help Desk Flask + PostgreSQL funcionando!"
    }


# =========================
# USUÁRIOS
# =========================

@app.route("/usuarios", methods=["GET"])
def listar_usuarios():
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, nome, email, setor, ativo
                FROM usuarios
                ORDER BY id;
            """)
            usuarios = cur.fetchall()

    return usuarios, 200


@app.route("/usuarios", methods=["POST"])
def cadastrar_usuario():
    dados = request.get_json()

    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO usuarios (nome, email, setor)
                VALUES (%s, %s, %s)
                RETURNING id, nome, email, setor, ativo;
            """, (
                dados["nome"],
                dados["email"],
                dados.get("setor")
            ))

            novo_usuario = cur.fetchone()
            conn.commit()

    return novo_usuario, 201


# =========================
# CHAMADOS
# =========================

@app.route("/chamados", methods=["GET"])
def listar_chamados():
    status = request.args.get("status")
    prioridade = request.args.get("prioridade")

    query = """
        SELECT
            chamados.id,
            chamados.titulo,
            chamados.descricao,
            chamados.status,
            chamados.prioridade,
            chamados.ativo,
            usuarios.nome AS usuario,
            usuarios.email,
            chamados.criado_em,
            chamados.atualizado_em
        FROM chamados
        INNER JOIN usuarios ON chamados.usuario_id = usuarios.id
        WHERE chamados.ativo = TRUE
    """

    parametros = []

    if status:
        query += " AND chamados.status = %s"
        parametros.append(status)

    if prioridade:
        query += " AND chamados.prioridade = %s"
        parametros.append(prioridade)

    query += " ORDER BY chamados.id DESC;"

    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(query, parametros)
            chamados = cur.fetchall()

    return chamados, 200


@app.route("/chamados/<int:chamado_id>", methods=["GET"])
def buscar_chamado(chamado_id):
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    chamados.id,
                    chamados.titulo,
                    chamados.descricao,
                    chamados.status,
                    chamados.prioridade,
                    chamados.ativo,
                    usuarios.nome AS usuario,
                    usuarios.email,
                    chamados.criado_em,
                    chamados.atualizado_em
                FROM chamados
                INNER JOIN usuarios ON chamados.usuario_id = usuarios.id
                WHERE chamados.id = %s;
            """, (chamado_id,))

            chamado = cur.fetchone()

    if chamado is None:
        return {"erro": "Chamado não encontrado"}, 404

    return chamado, 200


@app.route("/chamados", methods=["POST"])
def abrir_chamado():
    dados = request.get_json()

    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO chamados (
                    titulo,
                    descricao,
                    prioridade,
                    usuario_id
                )
                VALUES (%s, %s, %s, %s)
                RETURNING id, titulo, descricao, status, prioridade, usuario_id, ativo;
            """, (
                dados["titulo"],
                dados["descricao"],
                dados.get("prioridade", "media"),
                dados["usuario_id"]
            ))

            novo_chamado = cur.fetchone()
            conn.commit()

    return novo_chamado, 201


@app.route("/chamados/<int:chamado_id>", methods=["PUT"])
def atualizar_chamado(chamado_id):
    dados = request.get_json()

    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE chamados
                SET titulo = %s,
                    descricao = %s,
                    status = %s,
                    prioridade = %s,
                    atualizado_em = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING id, titulo, descricao, status, prioridade, ativo;
            """, (
                dados["titulo"],
                dados["descricao"],
                dados["status"],
                dados["prioridade"],
                chamado_id
            ))

            chamado_atualizado = cur.fetchone()
            conn.commit()

    if chamado_atualizado is None:
        return {"erro": "Chamado não encontrado"}, 404

    return chamado_atualizado, 200


@app.route("/chamados/<int:chamado_id>/status", methods=["PATCH"])
def atualizar_status_chamado(chamado_id):
    dados = request.get_json()

    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE chamados
                SET status = %s,
                    atualizado_em = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING id, titulo, status, prioridade, ativo;
            """, (
                dados["status"],
                chamado_id
            ))

            chamado_atualizado = cur.fetchone()
            conn.commit()

    if chamado_atualizado is None:
        return {"erro": "Chamado não encontrado"}, 404

    return chamado_atualizado, 200


@app.route("/chamados/<int:chamado_id>", methods=["DELETE"])
def deletar_chamado(chamado_id):
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE chamados
                SET ativo = FALSE,
                    atualizado_em = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING id, titulo, status, prioridade, ativo;
            """, (chamado_id,))

            chamado_desativado = cur.fetchone()
            conn.commit()

    if chamado_desativado is None:
        return {"erro": "Chamado não encontrado"}, 404

    return {
        "mensagem": "Chamado desativado com sucesso",
        "chamado": chamado_desativado
    }, 200


# =========================
# RELATÓRIOS
# =========================

@app.route("/relatorios/resumo", methods=["GET"])
def relatorio_status():
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT status, COUNT(*) AS total
                FROM chamados
                WHERE ativo = TRUE
                GROUP BY status
                ORDER BY total DESC;
            """)

            resumo = cur.fetchall()

    return resumo, 200


@app.route("/relatorios/prioridade", methods=["GET"])
def relatorio_prioridade():
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT prioridade, COUNT(*) AS total
                FROM chamados
                WHERE ativo = TRUE
                GROUP BY prioridade
                ORDER BY total DESC;
            """)

            resumo = cur.fetchall()

    return resumo, 200


if __name__ == "__main__":
    app.run(debug=True)