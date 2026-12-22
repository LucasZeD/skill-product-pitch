# Instalação e uso em outro repositório

Este pacote é uma skill do Codex para apresentações e demos, sem contas/APIs configuradas.

1. Extraia o ZIP. Copie a pasta `product-pitch` inteira para `.agents/skills/product-pitch` na raiz do **novo repositório**, ou peça ao agente para ler o `SKILL.md` diretamente.
2. Invoque `$product-pitch` ou diga: "Use a skill product-pitch para preparar uma apresentação do sistema deste repositório."
3. A skill perguntará qual modalidade (comercial, corporativo ou treinamento), o CTA específico e o tipo de narração (muda, local, externa ou adiada). Exemplo comercial: "Quero um vídeo para captar testadores; CTA entrar na beta; narração local PT-BR." Ela confirma voz/legendas, evidências e duração antes de gravar.
4. Continue cada etapa com os artefatos e sua aprovação. O agente não deve presumir uma aprovação, inventar um link ou converter silenciosamente o final em um roteiro corporativo.

Teste do helper de timing (Python 3.9+):
```powershell
python .agents/skills/product-pitch/scripts/timing.py --self-test
python .agents/skills/product-pitch/scripts/timing.py plan .agents/skills/product-pitch/templates/timeline.json --out dist/presentation/timing-example
python .agents/skills/product-pitch/scripts/timing.py audit .agents/skills/product-pitch/templates/timeline.json --out dist/presentation/timing-example
python .agents/skills/product-pitch/scripts/dublagem.py --self-test
```

O helper de timing cria SRT + offsets; não captura ou sintetiza mídia. O helper de dublagem requer dependências próprias apenas nos comandos que as utilizam. Leia `references/local-narration.md` após a escolha local. Modelos, caches, gravações de teste, fontes e amostras específicas de clientes não acompanham a skill. Instale ferramentas apenas na máquina autorizada e mantenha as mídias temporárias fora do Git.
