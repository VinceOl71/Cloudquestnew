# Verify: compile and test without Unity

`Tools/Verify/run.sh` checks the game scripts when Unity is not available
(for example in a cloud session). It exits 0 only when both checks pass.

1. **Compile check.** Copies `Assets/Scripts` to `Tools/Verify/.build/Scripts`
   and compiles it against Unity's engine assemblies from the
   `UnityEngine.Modules` 2021.3.33 NuGet package.
   - Unity 6 renamed `Rigidbody2D.velocity` to `linearVelocity` (and `drag` /
     `angularDrag` to `linearDamping` / `angularDamping`). The 2021 assemblies
     only know the old names, so the copy is rewritten to use them. The real
     scripts keep the Unity 6 names.
   - The Input System package is not on NuGet. `Compile/InputSystemStubs.cs`
     stands in for the keys and buttons the scripts use. When a script starts
     using a new key, add it there.
   - A compile pass here is not a guarantee Unity 6 will compile: an API that
     exists in Unity 2021 but was removed in Unity 6 would slip through.
2. **Unit tests.** `Tests/Tests.csproj` (NUnit) compiles the plain-C# rule
   files (no `UnityEngine`) by relative path and tests them. To test a new
   rule file, add it to the `<Compile Include>` list there.

Needs the .NET 8 SDK (`apt-get install -y dotnet-sdk-8.0` on Ubuntu 24.04).
`Tools/` is outside `Assets/`, so Unity never imports any of this.
