Cartão de foto para o produto ou a pessoa em destaque: a foto preenche o cartão e uma faixa de Liquid Glass claro fica por cima.

- Classe `lt-photo-card` dentro de `lt-material`; a foto é um `img` (o retrato leva `lt-photo-card__portrait`, que sobe o enquadramento para o rosto).
- A faixa é `lt-glass lt-glass--clear lt-photo-card__strip`. Por baixo dela há o escurecimento de 35% (`glass-dim`), a regra da Apple para texto claro sobre foto clara. O texto é `on-chrome`, branco nos dois temas.
- `--sm`: quatro por linha, texto empilhado. `--wide`: dois por linha, foto na metade direita e texto em `ink` sobre o material.
- Sem foto, `lt-photo-card__ph` mostra um ícone sobre o degradê rosa e pêssego.
- Fotos de produto: site oficial da marca, uso ilustrativo. Retratos: gerados por IA, e o painel diz isso.
