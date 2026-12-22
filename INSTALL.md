# Instalação e uso em outro repositório

Este pacote é apenas a skill do Codex, não um pitch pronto nem um serviço de vídeo. Nenhuma conta/API é configurada e a narração externa é opcional e adiada por padrão.

1. Extraia o ZIP em um diretório de trabalho. A pasta `product-pitch` contém `SKILL.md` e todos os recursos. Copie a pasta inteira para `.agents/skills/product-pitch` na raiz do **novo repositório** (discovery de skills de projeto), conforme a versão instalada do Codex; se o cliente não descobrir a skill, abra novo chat no repositório e peça explicitamente que leia o `SKILL.md` nesse caminho. Não copie arquivos de projeto, credenciais ou capturas do repositório anterior.
2. Abra o Codex na raiz desse repositório. Invoque `$product-pitch` ou diga, por exemplo:

   > Use $product-pitch para preparar um pitch de venda de até 5 minutos do sistema deste repositório. Leia os documentos, use dados sintéticos, priorize funcionalidades e ganhos por perfil, com ações visuais enquanto cada fala acontece. Quero primeiro o briefing e o roteiro para validar; depois, MP4 mudo com SRT e PPTX editável. Não use HeyGen/narração agora.

3. Para continuar uma etapa aprovada, referencie o artefato/status e diga qual etapa foi aprovada. Não diga que área aprovou se isso ainda não aconteceu.
4. Para testar o helper local (Python 3.9+):

   ```powershell
   python .agents/skills/product-pitch/scripts/timing.py --self-test
   python .agents/skills/product-pitch/scripts/timing.py plan .agents/skills/product-pitch/templates/timeline.json --out dist/presentation/timing-example
   python .agents/skills/product-pitch/scripts/timing.py audit .agents/skills/product-pitch/templates/timeline.json --out dist/presentation/timing-example
   ```

   O JSON de exemplo é curto e genérico, apenas para demonstrar o formato. Configure os limites reais do pitch, cenas e ações no seu projeto. O helper cria SRT + offsets, não grava vídeo, não sintetiza voz e não substitui revisão visual. FFmpeg/ffprobe, Playwright e ferramentas de edição/PPTX só são necessários às etapas que efetivamente produzem/auditam mídia e deck. A auditoria opcional `--media-dir` usa ffprobe instalado; o restante funciona sem dependências externas.

Para compartilhamento independente, mantenha o nome e estrutura da pasta. A skill pode ser usada por qualquer sistema sem referência ao produto original.
