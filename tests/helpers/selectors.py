# Seletores do timewall do Rollercoin
# Serão ajustados após inspeção real do DOM

SELECTORS = {
    # Container principal da campanha
    "campaign_card": ".campaign-card, .offer-card, [data-testid='campaign-card']",

    # Botão VIEW
    "view_button": "button:has-text('VIEW'), button:has-text('Ver'), [data-testid='view-button']",

    # Temporizador / duração
    "duration_text": "text=5 sec, text=seg, .duration, [data-testid='duration']",

    # Recompensa
    "reward_text": "text=RLT, .reward, [data-testid='reward']",

    # ID da campanha
    "campaign_id": "text=Campaign ID:, [data-testid='campaign-id']",

    # Logo / título do timewall
    "timewall_logo": "img[alt*='timewall'], img[alt*='Timewall'], .timewall-logo",

    # Aviso / disclaimer
    "disclaimer": ".disclaimer, .disclaimer-text",
}