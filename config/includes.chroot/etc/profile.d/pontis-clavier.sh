# Le bureau (labwc) ne lit pas /etc/default/keyboard : sans ces variables, il tape en clavier américain
# alors que la page de connexion et le système sont réglés autrement (mot de passe refusé).
if [ -r /etc/default/keyboard ] && [ -z "${XKB_DEFAULT_LAYOUT:-}" ]; then
    eval "$(sed -n 's/^XKB\(MODEL\|LAYOUT\|VARIANT\|OPTIONS\)=/export XKB_DEFAULT_\1=/p' /etc/default/keyboard)"
fi
