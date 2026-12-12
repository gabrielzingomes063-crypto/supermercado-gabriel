from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from functools import wraps

from database import db, Produto, Cliente, Funcionario, Fornecedor, Venda, ItemVenda

app = Flask(__name__)

app.config["SECRET_KEY"] = "troque-esta-chave-por-uma-chave-secreta"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///supermercado.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


def login_obrigatorio(funcao):
    @wraps(funcao)
    def verificar(*args, **kwargs):
        if "funcionario_id" not in session:
            return redirect(url_for("login"))
        return funcao(*args, **kwargs)
    return verificar


@app.route("/")
def inicio():
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")

        funcionario = Funcionario.query.filter_by(usuario=usuario).first()

        if funcionario and check_password_hash(funcionario.senha, senha):
            session["funcionario_id"] = funcionario.id
            return redirect(url_for("dashboard"))

        flash("Usuário ou senha incorretos.")

    return render_template("login.html")


@app.route("/configurar", methods=["GET", "POST"])
def configurar():
    if Funcionario.query.first():
        return redirect(url_for("login"))

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")

        if not nome or not usuario or len(senha) < 8:
            flash("Preencha os campos. A senha deve ter pelo menos 8 caracteres.")
            return render_template("configurar.html")

        funcionario = Funcionario(
            nome=nome,
            usuario=usuario,
            senha=generate_password_hash(senha),
            cargo="Administrador"
        )

        db.session.add(funcionario)
        db.session.commit()

        flash("Administrador criado! Agora faça o login.")
        return redirect(url_for("login"))

    return render_template("configurar.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_obrigatorio
def dashboard():
    return render_template("dashboard.html")


@app.route("/produtos")
@login_obrigatorio
def produtos():
    lista = Produto.query.order_by(Produto.nome).all()
    return render_template("produtos.html", produtos=lista)


@app.route("/produtos/adicionar", methods=["POST"])
@login_obrigatorio
def adicionar_produto():
    try:
        produto = Produto(
            nome=request.form.get("nome", "").strip(),
            codigo=request.form.get("codigo", "").strip() or None,
            preco=float(request.form.get("preco", 0)),
            quantidade=int(request.form.get("quantidade", 0)),
            categoria=request.form.get("categoria", "").strip()
        )

        if not produto.nome or produto.preco < 0 or produto.quantidade < 0:
            flash("Confira os dados do produto.")
            return redirect(url_for("produtos"))

        db.session.add(produto)
        db.session.commit()
        flash("Produto cadastrado com sucesso!")

    except (ValueError, TypeError):
        db.session.rollback()
        flash("Preço ou quantidade inválidos.")
    except Exception:
        db.session.rollback()
        flash("Não foi possível cadastrar. Verifique se o código já existe.")

    return redirect(url_for("produtos"))


@app.route("/estoque")
@login_obrigatorio
def estoque():
    lista = Produto.query.order_by(Produto.nome).all()
    return render_template("estoque.html", produtos=lista)


@app.route("/clientes")
@login_obrigatorio
def clientes():
    lista = Cliente.query.order_by(Cliente.nome).all()
    return render_template("clientes.html", clientes=lista)


@app.route("/clientes/adicionar", methods=["POST"])
@login_obrigatorio
def adicionar_cliente():
    nome = request.form.get("nome", "").strip()
    telefone = request.form.get("telefone", "").strip()

    if not nome:
        flash("Informe o nome do cliente.")
    else:
        db.session.add(Cliente(nome=nome, telefone=telefone))
        db.session.commit()
        flash("Cliente cadastrado!")

    return redirect(url_for("clientes"))


@app.route("/funcionarios")
@login_obrigatorio
def funcionarios():
    lista = Funcionario.query.order_by(Funcionario.nome).all()
    return render_template("funcionarios.html", funcionarios=lista)


@app.route("/funcionarios/adicionar", methods=["POST"])
@login_obrigatorio
def adicionar_funcionario():
    nome = request.form.get("nome", "").strip()
    usuario = request.form.get("usuario", "").strip()
    senha = request.form.get("senha", "")
    cargo = request.form.get("cargo", "").strip()

    if not nome or not usuario or len(senha) < 8:
        flash("Preencha os campos. A senha deve ter pelo menos 8 caracteres.")
    else:
        funcionario = Funcionario(
            nome=nome,
            usuario=usuario,
            senha=generate_password_hash(senha),
            cargo=cargo
        )
        db.session.add(funcionario)

        try:
            db.session.commit()
            flash("Funcionário cadastrado!")
        except Exception:
            db.session.rollback()
            flash("Esse nome de usuário já está cadastrado.")

    return redirect(url_for("funcionarios"))


@app.route("/fornecedores")
@login_obrigatorio
def fornecedores():
    lista = Fornecedor.query.order_by(Fornecedor.nome).all()
    return render_template("fornecedores.html", fornecedores=lista)


@app.route("/fornecedores/adicionar", methods=["POST"])
@login_obrigatorio
def adicionar_fornecedor():
    nome = request.form.get("nome", "").strip()
    telefone = request.form.get("telefone", "").strip()

    if not nome:
        flash("Informe o nome do fornecedor.")
    else:
        db.session.add(Fornecedor(nome=nome, telefone=telefone))
        db.session.commit()
        flash("Fornecedor cadastrado!")

    return redirect(url_for("fornecedores"))


@app.route("/caixa", methods=["GET"])
@login_obrigatorio
def caixa():
    lista = Produto.query.filter(Produto.quantidade > 0).order_by(Produto.nome).all()
    return render_template("caixa.html", produtos=lista)


@app.route("/caixa/adicionar", methods=["POST"])
@login_obrigatorio
def realizar_venda():
    try:
        produto_id = int(request.form.get("produto_id", 0))
        quantidade = int(request.form.get("quantidade", 0))

        produto = db.session.get(Produto, produto_id)

        if not produto or quantidade <= 0:
            flash("Selecione um produto e uma quantidade válida.")
            return redirect(url_for("caixa"))

        if produto.quantidade < quantidade:
            flash("Estoque insuficiente.")
            return redirect(url_for("caixa"))

        total = produto.preco * quantidade

        venda = Venda(total=total, data=datetime.now())
        db.session.add(venda)
        db.session.flush()

        item = ItemVenda(
            venda_id=venda.id,
            produto_id=produto.id,
            quantidade=quantidade,
            preco_unitario=produto.preco
        )

        produto.quantidade -= quantidade

        db.session.add(item)
        db.session.commit()

        flash("Venda registrada com sucesso!")

    except (ValueError, TypeError):
        db.session.rollback()
        flash("Dados da venda inválidos.")
    except Exception:
        db.session.rollback()
        flash("Não foi possível registrar a venda.")

    return redirect(url_for("caixa"))


@app.route("/relatorios")
@login_obrigatorio
def relatorios():
    lista = Venda.query.order_by(Venda.data.desc()).all()
    faturamento = sum(venda.total for venda in lista)

    return render_template(
        "relatorios.html",
        vendas=lista,
        faturamento=faturamento
    )


@app.errorhandler(404)
def pagina_nao_encontrada(erro):
    return render_template("404.html"), 404


@app.errorhandler(500)
def erro_servidor(erro):
    db.session.rollback()
    return render_template("500.html"), 500


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
