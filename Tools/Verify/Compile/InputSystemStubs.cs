// Stand-ins for the parts of Unity's Input System package the game scripts use.
// The package itself is not on NuGet, so the compile check uses these instead.
// Add a member here when a script starts using a new key or button.
namespace UnityEngine.InputSystem.Controls
{
    public class ButtonControl
    {
        public bool isPressed => false;
        public bool wasPressedThisFrame => false;
        public bool wasReleasedThisFrame => false;
    }

    public class KeyControl : ButtonControl { }

    public class Vector2Control
    {
        public Vector2 ReadValue() => Vector2.zero;
    }
}

namespace UnityEngine.InputSystem
{
    using UnityEngine.InputSystem.Controls;

    public class Keyboard
    {
        public static Keyboard current => null;

        public KeyControl aKey { get; } = new KeyControl();
        public KeyControl dKey { get; } = new KeyControl();
        public KeyControl spaceKey { get; } = new KeyControl();
        public KeyControl leftArrowKey { get; } = new KeyControl();
        public KeyControl rightArrowKey { get; } = new KeyControl();
        public KeyControl digit1Key { get; } = new KeyControl();
        public KeyControl digit2Key { get; } = new KeyControl();
        public KeyControl digit3Key { get; } = new KeyControl();
        public KeyControl digit4Key { get; } = new KeyControl();
        public KeyControl digit5Key { get; } = new KeyControl();
        public KeyControl numpad1Key { get; } = new KeyControl();
        public KeyControl numpad2Key { get; } = new KeyControl();
        public KeyControl numpad3Key { get; } = new KeyControl();
        public KeyControl numpad4Key { get; } = new KeyControl();
        public KeyControl numpad5Key { get; } = new KeyControl();
    }

    public class Mouse
    {
        public static Mouse current => null;

        public ButtonControl leftButton { get; } = new ButtonControl();
        public ButtonControl rightButton { get; } = new ButtonControl();
        public Vector2Control position { get; } = new Vector2Control();
    }
}
