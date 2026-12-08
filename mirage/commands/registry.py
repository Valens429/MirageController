"""Consulta unificada de comandos del sistema y comandos personalizados."""

ACTION_URL = "Abrir URL/Programa"
ACTION_POPUP = "Popup"
ACTION_CMD = "CMD"
ACTION_PS = "PowerShell"
DANGEROUS_ACTIONS = (ACTION_CMD, ACTION_PS)

ROLE_KEYS = ("all", "sub", "mod", "broadcaster")

_ACTION_ALIASES = {"Open URL/Program": ACTION_URL}
_ACTION_I18N = {
    ACTION_URL: "ui_act_url",
    ACTION_POPUP: "ui_act_popup",
    ACTION_CMD: "ui_act_cmd",
    ACTION_PS: "ui_act_ps",
}


def normalize_action(action):
    return _ACTION_ALIASES.get(action, action)


def action_i18n_key(action):
    return _ACTION_I18N.get(normalize_action(action), "ui_act_url")


class RegistryMixin:
    """Helpers para que la interfaz no tenga que saber dónde vive cada comando."""

    def all_command_names(self):
        return list(self.mis_comandos) + [c for c in self.custom_commands if c not in self.mis_comandos]

    def command_cfg(self, name):
        return self.mis_comandos.get(name) or self.custom_commands.get(name) or {}

    def is_custom(self, name):
        return name in self.custom_commands and name not in self.mis_comandos

    def command_is_danger(self, name):
        return bool(self.command_cfg(name).get("danger", False))

    def command_desc(self, name, t=None):
        t = t or self.t
        if name in self.mis_comandos:
            return t.get(f"desc_{name}", "")
        cfg = self.command_cfg(name)
        what = t[action_i18n_key(cfg.get("action", ACTION_URL))]
        args = cfg.get("args", "")
        if len(args) > 54:
            args = args[:51] + "…"
        return f"{what}: {args}"

    def role_label(self, key):
        return self.t.get(f"ui_role_{key}", key)

    def role_key_from_label(self, label):
        for key in ROLE_KEYS:
            if self.role_label(key) == label:
                return key
        return "all"
