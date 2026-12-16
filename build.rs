//! Generates `OUT_DIR/entity_crud.rs` and `OUT_DIR/bundled_ocs_py.rs`.

use std::env;
use std::fs;
use std::path::{Path, PathBuf};

include!("build/generate.rs");

fn main() {
    println!("cargo:rerun-if-changed=entity_manifest.json");
    println!("cargo:rerun-if-changed=build/generate.rs");

    let registry_json = ocs_plugin_api::get_embedded_type_registry_json();
    let registry: TypeRegistry = serde_json::from_str(registry_json)
        .expect("ocs_plugin_api's embedded type registry should be valid JSON");

    let manifest = Manifest::load(include_str!("entity_manifest.json"));

    let generated = generate_entity_crud(&manifest, &registry);

    let out_dir = PathBuf::from(env::var("OUT_DIR").expect("OUT_DIR set by cargo"));
    fs::write(out_dir.join("entity_crud.rs"), generated)
        .expect("failed to write generated entity_crud.rs");

    bundle_ocs_py(&out_dir);
}

fn bundle_ocs_py(out_dir: &Path) {
    println!("cargo:rerun-if-changed=OCS-py");

    let dest_path = out_dir.join("bundled_ocs_py.rs");
    let src_dir = Path::new("OCS-py");

    let mut code = String::from("const BUNDLED_OCS_PY: &[(&str, &[u8])] = &[\n");

    if let Ok(entries) = fs::read_dir(src_dir) {
        let mut files: Vec<_> = entries.flatten().collect();
        files.sort_by_key(|e| e.file_name());

        for entry in files {
            let path = entry.path();
            if path.is_file() {
                if let Some(name) = path.file_name().and_then(|n| n.to_str()) {
                    println!("cargo:rerun-if-changed=OCS-py/{name}");
                    let abs_path = fs::canonicalize(&path).unwrap_or_else(|_| path.clone());
                    let path_str = abs_path.to_string_lossy().replace('\\', "/");
                    code.push_str(&format!(
                        "    ({name:?}, include_bytes!({path_str:?})),\n"
                    ));
                }
            }
        }
    }

    code.push_str("];\n");
    fs::write(dest_path, code).expect("Failed to write bundled_ocs_py.rs");
}
