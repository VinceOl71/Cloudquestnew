using NUnit.Framework;

namespace CloudQuest.Tests
{
    public class LevelMessagesTests
    {
        [Test] public void Say_ThenCurrent_ReturnsText() { LevelMessages.Clear(); LevelMessages.Say("a", 10f, 3f); Assert.AreEqual("a", LevelMessages.Current(12.9f)); }
        [Test] public void Current_AfterItsSeconds_IsEmpty() { LevelMessages.Clear(); LevelMessages.Say("a", 10f, 3f); Assert.AreEqual("", LevelMessages.Current(13.01f)); }
        [Test] public void LaterSay_Replaces() { LevelMessages.Clear(); LevelMessages.Say("a", 1f); LevelMessages.Say("b", 2f); Assert.AreEqual("b", LevelMessages.Current(2.5f)); }
        [Test] public void Clear_Empties() { LevelMessages.Say("a", 1f); LevelMessages.Clear(); Assert.AreEqual("", LevelMessages.Current(1f)); }
    }
}
