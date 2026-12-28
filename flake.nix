{
  description = "Omgevingsbeleid API - development environment";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      devShells = forAllSystems (
        pkgs:
        let
          # Python version comes from .python-version
          pythonVersion = pkgs.lib.trim (builtins.readFile ./.python-version);
          python = pkgs."python${pkgs.lib.replaceStrings [ "." ] [ "" ] pythonVersion}";

          # Native libraries loaded at runtime by the Python dependencies:
          # - libstdc++ / zlib: needed by prebuilt wheels such as greenlet
          # - libspatialite: the SQLite extension used by the tests and local SQLite database
          runtimeLibs = [
            pkgs.stdenv.cc.cc.lib
            pkgs.zlib
            pkgs.libspatialite
          ];
          libPath = pkgs.lib.makeLibraryPath runtimeLibs;
          libPathVar = if pkgs.stdenv.hostPlatform.isDarwin then "DYLD_FALLBACK_LIBRARY_PATH" else "LD_LIBRARY_PATH";
        in
        {
          default = pkgs.mkShell {
            packages = [
              python
              pkgs.uv
              pkgs.gnumake
              pkgs.ruff
            ] ++ runtimeLibs;

            env = {
              # Use the Nix Python
              UV_PYTHON = python.interpreter;
              UV_PYTHON_DOWNLOADS = "never";
            };

            shellHook = ''
              export ${libPathVar}="${libPath}''${${libPathVar}:+:''$${libPathVar}}"
              uv sync --quiet
              # The ruff wheel from PyPI is a generic Linux binary that NixOS cannot run, so
              # point the venv at the Nix build instead (same version as uv.lock).
              ${pkgs.lib.optionalString pkgs.stdenv.hostPlatform.isLinux ''
                ln -sf ${pkgs.ruff}/bin/ruff .venv/bin/ruff
              ''}
              echo "Omgevingsbeleid API dev shell: run 'make test' to run the tests, 'make help' for more."
            '';
          };
        }
      );
    };
}
