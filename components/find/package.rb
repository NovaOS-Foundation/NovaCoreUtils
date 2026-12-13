# SPDX-License-Identifier: MIT
# Lancé avec brew ruby, depuis les sources vérifiées.
require "formula"
require "digest"
file = Pathname("/opt/homebrew/opt/findutils/.brew/findutils.rb")
abort "recette modifiée" unless Digest::SHA256.file(file).hexdigest ==
  "6da001528fe5dfe0704aaaaa08888aa6768de30798415e7a66a76eeb68c36b2f"
load file
pkg = Findutils.new("findutils", file, :stable, tap: CoreTap.instance)
root = Pathname.pwd.parent
abort "lot incorrect" unless root.parent.basename.to_s == "find-gnu" &&
  root.parent.parent.basename.to_s == "NovaCoreUtils" &&
  root.parent.parent.parent.basename.to_s == "OS-build"
pkg.define_singleton_method(:prefix) { |*| root/"pkg" }
pkg.define_singleton_method(:var) { root/"var" }
# Conserver les options de la formule hors identité et support du paquet.
# Éviter la journalisation globale et les réglages de parallélisme de brew.
pkg.define_singleton_method(:system) do |*args|
  if args.first == "./configure"
    abort "paquetage inattendu" unless args.delete("--with-packager=Homebrew")
    args.reject! { |arg| arg.start_with?("--with-packager-bug-reports=") }
    args << "--with-packager=NovaOS"
  end
  puts args.inspect
  $stdout.flush
  Kernel.system(*args, exception: true)
end
ENV.update("PATH"=>"/usr/bin:/bin:/usr/sbin:/sbin", "MAKEFLAGS"=>"-j1",
           "CC"=>"/usr/bin/clang", "CFLAGS"=>"-O2 -arch arm64",
           "TMPDIR"=>(root/"tmp").to_s, "CLANG_MODULE_CACHE_PATH"=>(root/"cache").to_s)
abort "préfixe existant" if pkg.prefix.exist?
pkg.install
