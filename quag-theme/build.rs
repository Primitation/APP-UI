//! Compiles the shared core, libquag (core/: C11, no dependencies), into this crate.
fn main() {
    let core = std::path::Path::new("core");
    let mut build = cc::Build::new();
    build.include(core.join("include")).std("c11").warnings(true);
    for entry in std::fs::read_dir(core.join("src")).expect("core/src") {
        let path = entry.expect("core/src entry").path();
        if path.extension().is_some_and(|e| e == "c") {
            build.file(&path);
        }
    }
    if build.get_compiler().is_like_msvc() {
        build.flag("/utf-8");
    }
    build.compile("quag");
    println!("cargo::rerun-if-changed=core/src");
    println!("cargo::rerun-if-changed=core/include");
}
