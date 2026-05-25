"""API Tab — 厂商一键切换 Mixin"""
from ...core import config as cfg_mod


class ModelSwitchMixin:
    """快捷切换到各厂商模型（百度千帆 / DeepSeek / 小米 MiMo / 通用）"""

    def _switch_to_qianfan(self):
        self._save_current_keys_to_memory()
        self.url_var.set(cfg_mod.PROVIDER_URLS["qianfan"])
        self.model_var.set("🆓 ERNIE-4.5-Turbo-32K")
        self.model_id_label.config(text="ID: " + cfg_mod.display_name_to_model_id(self.model_var.get()))
        self._current_key_type = "qianfan"
        self._load_keys_to_ui()

    def _switch_to_deepseek(self):
        self._save_current_keys_to_memory()
        self.url_var.set(cfg_mod.PROVIDER_URLS["deepseek"])
        self.model_var.set("🐋 DeepSeek-V4-Flash (官方)")
        self.model_id_label.config(text="ID: " + cfg_mod.display_name_to_model_id(self.model_var.get()))
        self._current_key_type = "other"
        self._load_keys_to_ui()

    def _switch_to_mimo(self):
        self._save_current_keys_to_memory()
        self.url_var.set(cfg_mod.PROVIDER_URLS["mimo"])
        self.model_var.set("📱 MiMo-V2.5-Pro")
        self.model_id_label.config(text="ID: " + cfg_mod.display_name_to_model_id(self.model_var.get()))
        self._current_key_type = "other"
        self._load_keys_to_ui()

    def _switch_to_model(self, disp_name):
        """通用模型切换：根据显示名自动设置 URL / Key池 / 下拉框"""
        self._save_current_keys_to_memory()
        url = cfg_mod.get_url_for_model(disp_name)
        if url:
            self.url_var.set(url)
        self.model_var.set(disp_name)
        self.model_id_label.config(text="ID: " + cfg_mod.display_name_to_model_id(disp_name))
        self._current_key_type = cfg_mod.key_pool_for_model(disp_name)
        self._load_keys_to_ui()
