# Gunship CQB

Simulador tático de combate em primeira pessoa inspirado em *The Expanse*. Controle uma canhoneira de classe corveta, gerencie sistemas de defesa PDC e engaje em combates espaciais de alta letalidade.



https://github.com/user-attachments/assets/ecdd8080-2176-40ab-9e0d-d98996f7fd1c



## Requisitos
- Python 3.10 ou superior
- Pygame 2.6.1 ou superior

## Instalação
```bash
pip install pygame
python main.py
```

## Comandos
| Tecla | Função |
|---|---|
| Setas / WASD | Controle de direção (Pitch/Yaw) |
| ESPAÇO | Disparo de arma selecionada |
| TAB | Alternar entre CANNON e TORPEDO |
| ENTER | Ativar defesa automática PDC / Disparo direto em lock |
| R | Reiniciar simulação após destruição |
| ESC | Sair |

## Mecânicas de Jogo

### Armamentos
- **CANNON**: Arma principal de curta/média distância. Dispara rajadas de 10 projéteis. Implementação utiliza detecção de colisão por volume varrido (swept volume) para garantir precisão em altas velocidades.
- **TORPEDO**: Míssil teleguiado. Requer travamento de mira (Lock-on). Inimigos possuem lógica de evasão com 10% de probabilidade de sucesso ao detectar um míssil.

### Defesa de Ponto (PDC)
O sistema PDC (Point Defense Cannon) é automatizado e focado em interceptação de torpedos. 
- Ao pressionar ENTER, o sistema busca e dispara contra ameaças próximas por 2 segundos.
- Quando o HUD indica trava em um torpedo inimigo, o comando ENTER realiza um disparo de precisão direto no alvo.

### Dano e Colisão
- Torpedos inimigos causam 80 de dano. A nave do jogador possui 100 de integridade total.
- O sistema de colisão é adaptativo, ajustando o raio de detecção com base na proximidade do alvo para evitar falhas de registro em combate próximo.

## Contribuição
O projeto está aberto a colaborações. Áreas de interesse:
- Otimização da engine de partículas.
- Implementação de novos comportamentos de IA para as naves inimigas.
- Melhoria dos assets de cockpit e sprites.

Para contribuir, realize um fork do repositório e envie um pull request com a descrição detalhada das mudanças.

## Licença
MIT
