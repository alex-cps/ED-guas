const qrcode = require("qrcode-terminal");
const { Client, LocalAuth } = require("whatsapp-web.js");

console.log("🚀 Iniciando chatbot...");

const client = new Client({
  authStrategy: new LocalAuth(),
  puppeteer: {
    headless: true,
    args: [
      "--no-sandbox",
      "--disable-setuid-sandbox",
      "--disable-dev-shm-usage"
    ]
  }
});

// Produtos
const produtos = {
  1: { nome: "Água Mineral Galão 10 Litros", preco: 10.00 },
  2: { nome: "Água Mineral Galão 20 Litros", preco: 15.00 },
  3: { nome: "Água Mineral Fardo com 12 (300ml)", preco: 30.00 }
};

const clientes = {};

const menu = (nome) => `
🛒 *Ed Águas Distribuidora de Água*

Olá, ${nome}! 👋

1️⃣ Água Mineral Galão 10L - R$ 10,00
2️⃣ Água Mineral Galão 20L - R$ 15,00
3️⃣ Fardo 12 (300ml) - R$ 30,00

4️⃣ Finalizar pedido
`;

client.on("qr", (qr) => qrcode.generate(qr, { small: true }));

client.on("ready", () => {
  console.log("✅ Bot conectado!");
});

client.on("message", async (msg) => {
  try {
    if (msg.from.endsWith("@g.us")) return;

    const numero = msg.from;
    const texto = msg.body.trim().toLowerCase();

    const contact = await msg.getContact();
    const nome = contact.pushname || "cliente";

    if (!clientes[numero]) {
      clientes[numero] = {
        nome,
        etapa: "produto",
        carrinho: [],
        produtoSelecionado: null,
        endereco: null,
        pagamento: null,
        troco: null
      };

      await client.sendMessage(numero, menu(nome));
      return;
    }

    const cliente = clientes[numero];

    if (texto === "4" && cliente.etapa === "produto") {
      if (cliente.carrinho.length === 0) {
        await client.sendMessage(numero, "❌ Carrinho vazio.");
        return;
      }

      cliente.etapa = "endereco";
      await client.sendMessage(numero, "📍 Informe o endereço de entrega:");
      return;
    }

    if (cliente.etapa === "endereco") {
      cliente.endereco = msg.body;
      cliente.etapa = "pagamento";

      await client.sendMessage(numero,
        `💳 Escolha o pagamento:

1️⃣ Pix
2️⃣ Débito
3️⃣ Crédito
4️⃣ Dinheiro`
      );
      return;
    }

    if (cliente.etapa === "pagamento") {
      const pagamentos = {
        "1": "Pix",
        "2": "Débito",
        "3": "Crédito",
        "4": "Dinheiro"
      };

      if (!pagamentos[texto]) {
        await client.sendMessage(numero, "❌ Opção inválida.");
        return;
      }

      cliente.pagamento = pagamentos[texto];

      if (texto === "4") {
        cliente.etapa = "troco";
        await client.sendMessage(numero, "💰 Deseja troco?\n\n1️⃣ Sim\n2️⃣ Não");
        return;
      }

      cliente.etapa = "confirmacao";
      await client.sendMessage(numero, "🧾 Digite 0️⃣ para finalizar o pedido.");
      return;
    }

    if (cliente.etapa === "troco") {
      if (texto === "1") cliente.troco = "Sim";
      else if (texto === "2") cliente.troco = "Não";
      else {
        await client.sendMessage(numero, "❌ Responda 1 ou 2");
        return;
      }

      cliente.etapa = "confirmacao";
      await client.sendMessage(numero, "🧾 Digite 0️⃣ para finalizar o pedido.");
      return;
    }

    if (cliente.etapa === "confirmacao" && texto === "0") {
      let total = 0;
      let resumo = `🧾 *PEDIDO CONFIRMADO*\n\n`;

      cliente.carrinho.forEach(item => {
        total += item.subtotal;
        resumo += `${item.nome} x${item.quantidade} - R$ ${item.subtotal.toFixed(2)}\n`;
      });

      resumo += `
📍 Endereço: ${cliente.endereco}
💳 Pagamento: ${cliente.pagamento}
💰 Troco: ${cliente.troco || "Não"}
-------------------------
💰 Total: R$ ${total.toFixed(2)}

Obrigado, ${cliente.nome}! 🙏`;

      await client.sendMessage(numero, resumo);

      delete clientes[numero];
      return;
    }

    if (cliente.etapa === "produto") {
      if (!produtos[texto]) {
        await client.sendMessage(numero, "❌ Código inválido.\n\n" + menu(cliente.nome));
        return;
      }

      cliente.produtoSelecionado = texto;
      cliente.etapa = "quantidade";

      await client.sendMessage(numero, "📦 Digite a quantidade:");
      return;
    }

    if (cliente.etapa === "quantidade") {
      const qtd = parseInt(texto);

      if (isNaN(qtd) || qtd <= 0) {
        await client.sendMessage(numero, "❌ Quantidade inválida.");
        return;
      }

      const produto = produtos[cliente.produtoSelecionado];
      const subtotal = produto.preco * qtd;

      cliente.carrinho.push({
        nome: produto.nome,
        quantidade: qtd,
        subtotal
      });

      cliente.etapa = "produto";

      await client.sendMessage(numero,
        `✅ Adicionado:\n\n${qtd}x ${produto.nome}\n💰 R$ ${subtotal.toFixed(2)}`
      );

      return;
    }

    await client.sendMessage(numero, menu(cliente.nome));

  } catch (err) {
    console.error("❌ Erro:", err);
  }
});

client.initialize();