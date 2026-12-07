"""Datos de los overlays que comparten la página y el diálogo de ajustes."""

OVERLAY_SPECS = {
    "counter": dict(icon="💀", title="ui_ovlc_counter", desc="ui_ovld_counter",
                    var="ovl_counter_var", toggle="toggle_overlay_counter", commands=["+1", "-1"]),
    "heart": dict(icon="❤️", title="ui_ovlc_heart", desc="ui_ovld_heart",
                  var="ovl_heart_var", toggle="toggle_overlay_heart", commands=["heart"]),
    "hype": dict(icon="🔥", title="ui_ovlc_hype", desc="ui_ovld_hype",
                 var="ovl_hype_var", toggle="toggle_overlay_hype", commands=["hype"]),
    "mascot": dict(icon="🐣", title="ui_ovlc_mascot", desc="ui_ovld_mascot",
                   var="ovl_mascot_var", toggle="toggle_overlay_mascot", commands=["feed", "pet"]),
}
