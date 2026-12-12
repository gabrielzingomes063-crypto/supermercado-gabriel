
import os
from datetime import datetime
from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)
from werkzeug.security import generate_password_hash, check_password_hash

from database import (
    db,
    Produto,
    Cliente,
    Funcionario,
    Fornecedor,
    Venda,
    ItemVenda
)


app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "chave-de-desenvolvimento"
)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///supermercado.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


# ==========================================
# PROTEÇÃO DAS PÁGINAS
# ==========================================

def login_obrigatorio(funcao):
    @wraps(funcao)
    def verificar(*args, **kwargs):
        if "funcionario_id" not in session:
            return redirect(url_for("login"))

        return funcao(*args, **kwargs)

    return verificar


# ==========================================
# PÁGINA INICIAL
# ==========================================

@app.route("/")
def inicio():
    return redirect(url_for("login"))


# ==========================================
# CRIAR PRIMEIRO ADMINISTRADOR
# ==========================================

@app.route("/configurar", methods=["GET", "POST"])
def configurar():

    # Só permite configurar se não existir funcionário.
    if Funcionario.query.first():
        return redirect(url_for("login"))

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")

        if not nome or not usuario or len(senha) < 8:
            flash("Preencha os campos e use uma senha de pelo menos 8 caracteres.")
            return redirect(url_for("configurar"))

        administrador = Funcionario(
            nome=nome,
            usuario=usuario,
            senha=generate_password_hash(senha),
            cargo="Administrador"
        )

        db.session.add(administrador)
        db.session.commit()

        flash("Administrador criado! Entre com seu usuário e senha.")
        return redirect(url_for("login"))

    return render_template("configurar.html")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if not Funcionario.query.first():
        return redirect(url_for("configurar"))

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")

        funcionario = Funcionario.query.filter_by(
            usuario=usuario
        ).first()

        if funcionario and check_password_hash(
            funcionario.senha,
            senha
        ):
            session.clear()

            session["funcionario_id"] = funcionario.id
            session["funcionario_nome"] = funcionario.nome
            session["funcionario_cargo"] = funcionario.cargo

            return redirect(url_for("dashboard"))

        flash("Usuário ou senha incorretos.")

    return render_template("login.html")


# ==========================================
# SAIR DO SISTEMA
# ==========================================

@app.route("/sair")
def sair():
    session.clear()
    return redirect(url_for("login"))


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/dashboard")
@login_obrigatorio
def dashboard():

    total_produtos = Produto.query.count()
    total_clientes = Cliente.query.count()
    total_funcionarios = Funcionario.query.count()

    vendas = Venda.query.all()

    faturamento = sum(
        venda.total for venda in vendas
    )

    return render_template(
        "dashboard.html",
        total_produtos=total_produtos,
        total_clientes=total_clientes,
        total_funcionarios=total_funcionarios,
        faturamento=faturamento
    )


# ==========================================
# PRODUTOS
# ==========================================

@app.route("/produtos")
@login_obrigatorio
def produtos():

    lista = Produto.query.order_by(
        Produto.nome
    ).all()

    return render_template(
        "produtos.html",
        produtos=lista
    )


@app.route("/produtos/adicionar", methods=["POST"])
@login_obrigatorio
def adicionar_produto():

    nome = request.form.get("nome", "").strip()
    codigo = request.form.get("codigo", "").strip()
    categoria = request.form.get("categoria", "").strip()

    try:
        preco = float(
            request.form.get("preco", "0").replace(",", ".")
        )
        quantidade = int(
            request.form.get("quantidade", "0")
        )
    except ValueError:
        flash("Preço ou quantidade inválidos.")
        return redirect(url_for("produtos"))

    if not nome or not codigo:
        flash("Informe o nome e o código do produto.")
        return redirect(url_for("produtos"))

    if preco < 0 or quantidade < 0:
        flash("Preço e quantidade não podem ser negativos.")
        return redirect(url_for("produtos"))

    existente = Produto.query.filter_by(
        codigo=codigo
    ).first()

    if existente:
        flash("Já existe um produto com esse código.")
        return redirect(url_for("produtos"))

    produto = Produto(
        nome=nome,
        codigo=codigo,
        categoria=categoria,
        preco=preco,
        quantidade=quantidade
    )

    db.session.add(produto)
    db.session.commit()

    flash("Produto cadastrado com sucesso!")

    return redirect(url_for("produtos"))


# ==========================================
# ESTOQUE
# ==========================================

@app.route("/estoque")
@login_obrigatorio
def estoque():

    lista = Produto.query.order_by(
        Produto.nome
    ).all()

    return render_template(
        "estoque.html",
        produtos=lista
    )


# ==========================================
# CLIENTES
# ==========================================

@app.route("/clientes")
@login_obrigatorio
def clientes():

    lista = Cliente.query.order_by(
        Cliente.nome
    ).all()

    return render_template(
        "clientes.html",
        clientes=lista
    )


@app.route("/clientes/adicionar", methods=["POST"])
@login_obrigatorio
def adicionar_cliente():

    nome = request.form.get("nome", "").strip()
    telefone = request.form.get("telefone", "").strip()

    if not nome:
        flash("Informe o nome do cliente.")
        return redirect(url_for("clientes"))

    cliente = Cliente(
        nome=nome,
        telefone=telefone
    )

    db.session.add(cliente)
    db.session.commit()

    flash("Cliente cadastrado com sucesso!")

    return redirect(url_for("clientes"))


# ==========================================
# FUNCIONÁRIOS
# ==========================================

@app.route("/funcionarios")
@login_obrigatorio
def funcionarios():

    lista = Funcionario.query.order_by(
        Funcionario.nome
    ).all()

    return render_template(
        "funcionarios.html",
        funcionarios=lista
    )


@app.route("/funcionarios/adicionar", methods=["POST"])
@login_obrigatorio
def adicionar_funcionario():

    if session.get("funcionario_cargo") != "Administrador":
        flash("Somente administradores podem cadastrar funcionários.")
        return redirect(url_for("funcionarios"))

    nome = request.form.get("nome", "").strip()
    usuario = request.form.get("usuario", "").strip()
    senha = request.form.get("senha", "")
    cargo = request.form.get("cargo", "Funcionário").strip()

    if not nome or not usuario or len(senha) < 8:
        flash("Preencha os dados e use uma senha de pelo menos 8 caracteres.")
        return redirect(url_for("funcionarios"))

    existente = Funcionario.query.filter_by(
        usuario=usuario
    ).first()

    if existente:
        flash("Esse nome de usuário já está cadastrado.")
        return redirect(url_for("funcionarios"))

    funcionario = Funcionario(
        nome=nome,
        usuario=usuario,
        senha=generate_password_hash(senha),
        cargo=cargo
    )

    db.session.add(funcionario)
    db.session.commit()

    flash("Funcionário cadastrado com sucesso!")

    return redirect(url_for("funcionarios"))


# ==========================================
# FORNECEDORES
# ==========================================

@app.route("/fornecedores")
@login_obrigatorio
def fornecedores():

    lista = Fornecedor.query.order_by(
        Fornecedor.nome
    ).all()

    return render_template(
        "fornecedores.html",
        fornecedores=lista
    )


@app.route("/fornecedores/adicionar", methods=["POST"])
@login_obrigatorio
def adicionar_fornecedor():

    nome = request.form.get("nome", "").strip()
    telefone = request.form.get("telefone", "").strip()

    if not nome:
        flash("Informe o nome do fornecedor.")
        return redirect(url_for("fornecedores"))

    fornecedor = Fornecedor(
        nome=nome,
        telefone=telefone
    )

    db.session.add(fornecedor)
    db.session.commit()

    flash("Fornecedor cadastrado com sucesso!")

    return redirect(url_for("fornecedores"))


# ==========================================
# CAIXA
# ==========================================

@app.route("/caixa")
@login_obrigatorio
def caixa():

    lista = Produto.query.order_by(
        Produto.nome
    ).all()

    return render_template(
        "caixa.html",
        produtos=lista
    )


@app.route("/caixa/vender", methods=["POST"])
@login_obrigatorio
def realizar_venda():

    try:
        produto_id = int(
            request.form.get("produto_id", "0")
        )
        quantidade = int(
            request.form.get("quantidade", "0")
        )
    except ValueError:
        flash("Dados da venda inválidos.")
        return redirect(url_for("caixa"))

    produto = db.session.get(Produto, produto_id)

    if not produto:
        flash("Produto não encontrado.")
        return redirect(url_for("caixa"))

    if quantidade <= 0:
        flash("A quantidade precisa ser maior que zero.")
        return redirect(url_for("caixa"))

    if produto.quantidade < quantidade:
        flash("Estoque insuficiente.")
        return redirect(url_for("caixa"))

    total = produto.preco * quantidade

    venda = Venda(
        total=total,
        data=datetime.now()
    )

    db.session.add(venda)
    db.session.flush()

    item = ItemVenda(
        venda_id=venda.id,
        produto_id=produto.id,
        quantidade=quantidade,
        preco_unitario=produto.preco
    )

    db.session.add(item)

    produto.quantidade -= quantidade

    db.session.commit()

    flash("Venda realizada com sucesso!")

    return redirect(url_for("caixa"))


# ==========================================
# RELATÓRIOS
# ==========================================

@app.route("/relatorios")
@login_obrigatorio
def relatorios():

    vendas = Venda.query.order_by(
        Venda.id.desc()
    ).all()

    total_vendas = len(vendas)

    faturamento = sum(
        venda.total for venda in vendas
    )

    return render_template(
        "relatorios.html",
        vendas=vendas,
        total_vendas=total_vendas,
        faturamento=faturamento
    )


# ==========================================
# PÁGINAS DE ERRO
# ==========================================

@app.errorhandler(404)
def pagina_nao_encontrada(erro):
    return render_template("404.html"), 404


@app.errorhandler(500)
def erro_interno(erro):
    db.session.rollback()
    return render_template("500.html"), 500


# ==========================================
# INICIAR SISTEMA
# ==========================================

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)
