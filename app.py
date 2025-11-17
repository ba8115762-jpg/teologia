# app.py

import sqlite3
from flask import Flask, render_template, request, redirect, url_for, g

app = Flask(__name__)
# O arquivo de banco de dados onde todas as perguntas e respostas são salvas
DATABASE = 'banco_perguntas.db' 

# --- Funções de Conexão com o Banco de Dados ---

def get_db_connection():
    """Cria e retorna a conexão com o banco de dados SQLite."""
    if 'db_conn' not in g:
        g.db_conn = sqlite3.connect(DATABASE)
        g.db_conn.row_factory = sqlite3.Row
    return g.db_conn

@app.teardown_appcontext
def close_connection(exception):
    """Fecha a conexão com o banco de dados ao final da requisição."""
    db = g.pop('db_conn', None)
    if db is not None:
        db.close()

def init_db():
    """Inicializa as tabelas do banco de dados (Perguntas e Respostas) se não existirem."""
    with app.app_context():
        db = get_db_connection()
        db.execute("""
            CREATE TABLE IF NOT EXISTS perguntas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                texto TEXT NOT NULL
            );
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS respostas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                aluno_nome TEXT NOT NULL,
                pergunta_id INTEGER NOT NULL,
                resposta TEXT NOT NULL,
                FOREIGN KEY (pergunta_id) REFERENCES perguntas (id)
            );
        """)
        db.commit()

with app.app_context():
    init_db()

# --- Rotas do Sistema ---

## 1. Rota do Professor (Dashboard)
@app.route('/', methods=['GET', 'POST'])
def professor_home():
    conn = get_db_connection()
    
    if request.method == 'POST':
        pergunta = request.form['pergunta']
        conn.execute('INSERT INTO perguntas (texto) VALUES (?)', (pergunta,))
        conn.commit()
        return redirect(url_for('professor_home'))

    perguntas = conn.execute('SELECT * FROM perguntas').fetchall()
    respostas = conn.execute("""
        SELECT 
            r.aluno_nome, 
            p.texto AS pergunta, 
            r.resposta 
        FROM respostas r
        JOIN perguntas p ON r.pergunta_id = p.id
        ORDER BY r.aluno_nome, p.id
    """).fetchall()
    
    return render_template('index.html', perguntas=perguntas, respostas=respostas)

## 2. Rota para Deletar uma Pergunta
@app.route('/delete_pergunta/<int:pergunta_id>', methods=['POST'])
def delete_pergunta(pergunta_id):
    conn = get_db_connection()
    # 1. Deleta todas as respostas associadas
    conn.execute('DELETE FROM respostas WHERE pergunta_id = ?', (pergunta_id,))
    # 2. Deleta a pergunta principal
    conn.execute('DELETE FROM perguntas WHERE id = ?', (pergunta_id,))
    conn.commit()
    return redirect(url_for('professor_home'))

## 3. Rota do Aluno (Responder Questionário) - FINAL
@app.route('/aluno', methods=['GET', 'POST'])
def aluno_responder():
    conn = get_db_connection()
    
    alert_message = None # Variável para a mensagem de sucesso
    
    if request.method == 'POST':
        aluno_nome = request.form['aluno_nome']
        
        # Salva as respostas no banco de dados
        for key, value in request.form.items():
            if key.startswith('pergunta_'):
                pergunta_id = key.split('_')[1]
                resposta = value
                
                conn.execute(
                    'INSERT INTO respostas (aluno_nome, pergunta_id, resposta) VALUES (?, ?, ?)',
                    (aluno_nome, pergunta_id, resposta)
                )
        
        conn.commit()
        
        # Define a mensagem que será exibida pelo alerta JavaScript no template
        alert_message = "Deus abençoe, sua resposta foi enviada ao professor!"

    perguntas = conn.execute('SELECT * FROM perguntas').fetchall()
    
    if not perguntas:
        return render_template('base.html', title='Aluno', content='<div class="card"><h2>Nenhuma pergunta disponível no momento.</h2></div>')

    # Renderiza aluno.html, passando a mensagem de alerta se o POST foi bem-sucedido
    return render_template('aluno.html', perguntas=perguntas, alert_message=alert_message)


# 4. Rota de Sucesso REMOVIDA
# Não usamos mais a rota /sucesso.

if __name__ == '__main__':
    app.run(debug=True)