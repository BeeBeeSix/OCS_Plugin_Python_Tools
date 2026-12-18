#[cfg(feature = "experimental-host-model")]
mod event_cache;
mod host_ctx;
#[cfg(feature = "experimental-host-model")]
mod input_cache;
mod ocs_module;
mod quad_scripts;
mod selection_cache;

use ocs_plugin_api::host::{BuiltinPlugin, HostApi, HostNotification};
use ocs_plugin_api::manifest::{ApiVersion, PluginManifest};
use ocs_plugin_api::ribbon::{CadModule, IconKind, ModuleEvent, RibbonGroup, RibbonItem, ToolDef};
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

pub(crate) const PLUGIN_ID: &str = "my.ocs.tools";

struct CustomTool {
    cmd: &'static str,
    cfg_cmd: &'static str,
    label: &'static str,
    cfg_label: &'static str,
    path: &'static str,
    dcl_cmd: Option<&'static str>,
}

fn leak_str(s: String) -> &'static str {
    Box::leak(s.into_boxed_str())
}

/// Locate the `OCS-py` folder containing `scripts.txt`.
include!(concat!(env!("OUT_DIR"), "/bundled_ocs_py.rs"));

fn platform_plugin_dir() -> PathBuf {
    #[cfg(target_os = "windows")]
    if let Ok(appdata) = std::env::var("APPDATA") {
        return PathBuf::from(appdata)
            .join("OpenCADStudio")
            .join("plugins")
            .join(PLUGIN_ID);
    }

    #[cfg(target_os = "macos")]
    if let Ok(home) = std::env::var("HOME") {
        return PathBuf::from(home)
            .join("Library")
            .join("Application Support")
            .join("OpenCADStudio")
            .join("plugins")
            .join(PLUGIN_ID);
    }

    #[cfg(target_os = "linux")]
    if let Ok(xdg) = std::env::var("XDG_CONFIG_HOME") {
        return PathBuf::from(xdg)
            .join("OpenCADStudio")
            .join("plugins")
            .join(PLUGIN_ID);
    } else if let Ok(home) = std::env::var("HOME") {
        return PathBuf::from(home)
            .join(".config")
            .join("OpenCADStudio")
            .join("plugins")
            .join(PLUGIN_ID);
    }

    PathBuf::from(".")
}

fn ocs_py_dir() -> &'static Path {
    static DIR: OnceLock<PathBuf> = OnceLock::new();
    DIR.get_or_init(|| {
        let dir = platform_plugin_dir().join("OCS-py");
        let _ = std::fs::create_dir_all(&dir);

        let pkg_ver = env!("CARGO_PKG_VERSION");
        let marker = dir.join(".bundled_version");
        let installed_ver = std::fs::read_to_string(&marker).unwrap_or_default();
        let is_upgrade = installed_ver.trim() != pkg_ver;

        // Automatically populates every file from OCS-py/*.* into the user's OCS-py folder
        for (name, bytes) in BUNDLED_OCS_PY {
            let target = dir.join(name);
            if !target.exists() || is_upgrade {
                let _ = std::fs::write(&target, bytes);
            }
        }

        if is_upgrade {
            let _ = std::fs::write(&marker, pkg_ver);
        }

        dir
    })
}




fn resolve_script_path(raw: &str, base_dir: &Path) -> String {
    let p = Path::new(raw);
    let full = if p.is_absolute() {
        p.to_path_buf()
    } else {
        base_dir.join(p)
    };
    full.to_string_lossy().replace('\\', "/")
}

fn configured_tools() -> &'static [CustomTool] {
    static TOOLS: OnceLock<Vec<CustomTool>> = OnceLock::new();
    TOOLS.get_or_init(|| {
        let base_dir = ocs_py_dir();
        let base_str = base_dir.to_string_lossy().replace('\\', "/");
        let scripts_file = base_dir.join("scripts.txt");

        let mut list = Vec::new();
        if let Ok(contents) = std::fs::read_to_string(&scripts_file) {
            for line in contents.trim_start_matches('\u{feff}').lines() {
                let line = line.trim();
                if line.is_empty() || line.starts_with('#') {
                    continue;
                }
                 let parts: Vec<&str> = line.splitn(4, '|').map(str::trim).collect();
                if parts.len() >= 2 && !parts[0].is_empty() && !parts[1].is_empty() {
                    let suffix = parts[0].trim_start_matches("MY_").to_uppercase();
                    let full_cmd = format!("MY_{suffix}");
                    let cfg_cmd = format!("MY_{suffix}_CFG");
                    let label = parts[1].to_string();
                    let cfg_label = format!("{label} Settings");

                    let resolved_py = if parts.len() >= 3 && !parts[2].is_empty() {
                        leak_str(resolve_script_path(parts[2], base_dir))
                    } else {
                        ""
                    };

                    let dcl_cmd = if parts.len() == 4 && !parts[3].is_empty() {
                        let expanded = parts[3].replace("{DIR}", &base_str);
                        Some(leak_str(expanded))
                    } else {
                        None
                    };

                    list.push(CustomTool {
                        cmd: leak_str(full_cmd),
                        cfg_cmd: leak_str(cfg_cmd),
                        label: leak_str(label),
                        cfg_label: leak_str(cfg_label),
                        path: resolved_py,
                        dcl_cmd,
                    });
                }
            }
        }

        if list.is_empty() {
            list.push(CustomTool {
                cmd: "MY_AREA2",
                cfg_cmd: "MY_AREA2_CFG",
                label: "Area Labeler",
                cfg_label: "Area Labeler Settings",
                path: leak_str(format!("{base_str}/Area.py")),
                dcl_cmd: Some(leak_str(format!(
                    r#"(setq *ocs-py-dir* "{base_str}") (load "{base_str}/area_dcl.lsp") (c:AREADLG)"#
                ))),
            });
        }
        list
    })
}

static MANIFEST: PluginManifest = PluginManifest {
    id: PLUGIN_ID,
    name: "My OCS Tools",
    version: env!("CARGO_PKG_VERSION"),
    description: "Custom Python tools for Open CAD Studio.",
    api_version: ApiVersion::CURRENT,
    ribbon_order: 65,
    xdata_apps: &["OCS_PY_CFG"],
    command_prefixes: &["MY_"],
};

struct CustomToolsModule;

impl CadModule for CustomToolsModule {
    fn id(&self) -> &'static str {
        "my_ocs_tools"
    }
    fn title(&self) -> &'static str {
        "My Tools"
    }
    fn ribbon_groups(&self) -> &[RibbonGroup] {
        static GROUPS: OnceLock<Vec<RibbonGroup>> = OnceLock::new();
        GROUPS.get_or_init(|| {
            let mut tools = Vec::new();
            for t in configured_tools() {
                if !t.path.is_empty() {
                    tools.push(RibbonItem::LargeTool(ToolDef {
                        id: t.cmd,
                        label: t.label,
                        icon: IconKind::Glyph("▶"),
                        event: ModuleEvent::Command(t.cmd.to_string()),
                    }));

                    if let Some(dcl) = t.dcl_cmd {
                        tools.push(RibbonItem::LargeTool(ToolDef {
                            id: t.cfg_cmd,
                            label: t.cfg_label,
                            icon: IconKind::Glyph("★"),
                            event: ModuleEvent::Command(dcl.to_string()),
                        }));
                    }
                } else if let Some(dcl) = t.dcl_cmd {
                    tools.push(RibbonItem::LargeTool(ToolDef {
                        id: t.cmd,
                        label: t.label,
                        icon: IconKind::Glyph("★"),
                        event: ModuleEvent::Command(dcl.to_string()),
                    }));
                }
            }

            vec![RibbonGroup {
                title: "Python Scripts",
                tools,
            }]
        })
    }
}
struct CustomToolsPlugin;

impl BuiltinPlugin for CustomToolsPlugin {
    fn manifest(&self) -> &'static PluginManifest {
        &MANIFEST
    }
    fn ribbon(&self) -> Box<dyn CadModule> {
        Box::new(CustomToolsModule)
    }
    fn dispatch(&self, host: &mut dyn HostApi, cmd: &str) -> bool {
        let raw_verb = cmd.split_whitespace().next().unwrap_or("");
        let verb = raw_verb.trim_start_matches(['_', '.']).to_uppercase();

        if let Some(tool) = configured_tools().iter().find(|t| t.cmd == verb) {
            run_file(host, tool.cmd, tool.path, None);
            return true;
        }


        if let Some(rest) = cmd.trim_start_matches(['_', '.']).strip_prefix("MY_RESUME") {
            let rest = rest.trim();
            let (token, path) = rest.split_once(char::is_whitespace).unwrap_or((rest, ""));
            match (token.parse::<u64>(), path.trim()) {
                (Ok(token), path) if !path.is_empty() => {
                    run_file(host, "MY_RESUME", path, Some(token))
                }
                _ => host.push_error("MY_RESUME: expected a drag token and a file path"),
            }
            return true;
        }

        if verb.starts_with("MY_") {
            host.push_error(&format!("My Tools: unknown command '{verb}'"));
            return true;
        }

        false
    }

    fn on_quad_action(
        &mut self,
        host: &mut dyn HostApi,
        panel_id: &str,
        control_id: &str,
        handles: &[ocs_plugin_api::host::Handle],
        type_keys: &[&str],
        pick_point: [f64; 3],
    ) {
        let Some(code) = quad_scripts::code(panel_id, control_id) else {
            return;
        };
        let handles: Vec<u64> = handles.iter().map(|handle| handle.value()).collect();
        let type_keys: Vec<String> = type_keys.iter().map(|key| key.to_string()).collect();
        run_code(
            host,
            "MY_QUAD",
            &format!("<quad {panel_id}.{control_id}>"),
            &code,

            |vm, scope| {
                let handles = vm
                    .ctx
                    .new_list(handles.iter().map(|h| vm.new_pyobj(*h)).collect());
                let keys = vm
                    .ctx
                    .new_list(type_keys.iter().map(|k| vm.new_pyobj(k.clone())).collect());
                let point = vm
                    .ctx
                    .new_list(pick_point.iter().map(|v| vm.new_pyobj(*v)).collect());
                for (name, value) in [("handles", handles), ("type_keys", keys), ("pick_point", point)]
                {
                    scope
                        .globals
                        .set_item(name, value.into(), vm)
                        .map_err(|exc| exception_to_string(vm, &exc))?;
                }
                Ok(())
            },
        );
    }

    fn on_notification(&mut self, _command_id: Option<u64>, notification: HostNotification) {
        #[cfg(feature = "experimental-host-model")]
        event_cache::observe(&notification);
        match notification {
            HostNotification::SelectionChanged { handles } => selection_cache::set(handles),
            HostNotification::SelectionChangedV4 { handles, .. } => selection_cache::set(handles),
            _ => {}
        }
    }
}

fn run_file(host: &mut dyn HostApi, command: &'static str, path: &str, resume: Option<u64>) {
    let source = match std::fs::read_to_string(path) {
        Ok(text) => text,
        Err(err) => {
            host.push_error(&format!("{command}: cannot read {path}: {err}"));
            return;
        }
    };

    let dir_str = ocs_py_dir().to_string_lossy().replace('\\', "/");
    let _script = host_ctx::ScriptGuard::set(path, resume);
    if run_code(host, command, path, &source, |vm, scope| {
        scope
            .globals
            .set_item("__file__", vm.new_pyobj(path), vm)
            .map_err(|exc| exception_to_string(vm, &exc))?;
        scope
            .globals
            .set_item("__ocs_py_dir__", vm.new_pyobj(dir_str.as_str()), vm)
            .map_err(|exc| exception_to_string(vm, &exc))?;
        Ok(())
    }) {
        host.push_output(&format!("{command}: completed"));
    }
}


fn run_code(
    host: &mut dyn HostApi,
    command: &'static str,
    name: &str,
    source: &str,
    bind: impl FnOnce(&rustpython_vm::VirtualMachine, &rustpython_vm::scope::Scope) -> Result<(), String>,
) -> bool {
    let guard = host_ctx::HostGuard::set(host, command);

    let builder = rustpython_vm::Interpreter::builder(Default::default());
    let ocs_def = ocs_module::module_def(&builder.ctx);
    let interp = builder.add_native_module(ocs_def).build();

    let outcome = interp.enter(|vm| -> Result<String, String> {
        let output = install_output_capture(vm)?;
        let scope = vm.new_scope_with_builtins();
        let ocs = vm
            .import("ocs", 0)
            .map_err(|exc| exception_to_string(vm, &exc))?;
        scope
            .globals
            .set_item("ocs", ocs, vm)
            .map_err(|exc| exception_to_string(vm, &exc))?;
        #[cfg(feature = "experimental-host-model")]
        install_document_model(vm, &scope)?;
        bind(vm, &scope)?;
        let code_obj = vm
            .compile(source, rustpython_vm::compiler::Mode::Exec, name.to_string())
            .map_err(|err| err.to_string())?;
        vm.run_code_obj(code_obj, scope)
            .map_err(|exc| exception_to_string(vm, &exc))?;
        captured_output(vm, &output)
    });

    drop(guard);

    match outcome {
        Ok(printed) => {
            if !printed.is_empty() {
                host.push_output(&printed);
            }
            true
        }
        Err(err) => {
            host.push_error(&err);
            false
        }
    }
}

#[cfg(feature = "experimental-host-model")]
fn install_document_model(
    vm: &rustpython_vm::VirtualMachine,
    scope: &rustpython_vm::scope::Scope,
) -> Result<(), String> {
    let code = vm
        .compile(
            include_str!("document_model.py"),
            rustpython_vm::compiler::Mode::Exec,
            "<ocs_document_model>".to_owned(),
        )
        .map_err(|error| error.to_string())?;
    vm.run_code_obj(code, scope.clone())
        .map_err(|exc| exception_to_string(vm, &exc))?;
    Ok(())
}

fn install_output_capture(
    vm: &rustpython_vm::VirtualMachine,
) -> Result<rustpython_vm::PyObjectRef, String> {
    let sys = vm
        .import("sys", 0)
        .map_err(|exc| exception_to_string(vm, &exc))?;
    let io = vm
        .import("_io", 0)
        .map_err(|exc| exception_to_string(vm, &exc))?;
    let output = vm
        .call_method(&io, "StringIO", ())
        .map_err(|exc| exception_to_string(vm, &exc))?;
    sys.set_attr("stdout", output.clone(), vm)
        .map_err(|exc| exception_to_string(vm, &exc))?;
    sys.set_attr("stderr", output.clone(), vm)
        .map_err(|exc| exception_to_string(vm, &exc))?;
    Ok(output)
}

fn captured_output(
    vm: &rustpython_vm::VirtualMachine,
    output: &rustpython_vm::PyObjectRef,
) -> Result<String, String> {
    vm.call_method(output, "getvalue", ())
        .and_then(|value| value.str(vm))
        .map(|value| value.to_string().trim_end_matches('\n').to_owned())
        .map_err(|exc| exception_to_string(vm, &exc))
}

fn exception_to_string(
    vm: &rustpython_vm::VirtualMachine,
    exc: &rustpython_vm::builtins::PyBaseExceptionRef,
) -> String {
    let exc_obj: rustpython_vm::PyObjectRef = exc.clone().into();
    let type_name = exc_obj.class().name().to_string();
    let message = exc_obj.str(vm).map(|s| s.to_string()).unwrap_or_default();
    format!("{type_name}: {message}")
}

ocs_plugin_api::export_plugin!(CustomToolsPlugin);
