using NUnit.Framework;

namespace CloudQuest.Tests
{
    public class StormScienceTests
    {
        [TestCase(StormStage.LowPressureArea, "Low-Pressure Area", "No signal")]
        [TestCase(StormStage.TropicalDepression, "Tropical Depression", "Signal No. 1")]
        [TestCase(StormStage.TropicalStorm, "Tropical Storm", "Signal No. 2")]
        [TestCase(StormStage.Typhoon, "Typhoon", "Signal No. 4")]
        [TestCase(StormStage.AfterTheStorm, "After the storm", "Signals lifted")]
        public void Words_MatchRunThrough(StormStage s, string name, string signal) { Assert.AreEqual(name, StormScience.Name(s)); Assert.AreEqual(signal, StormScience.Signal(s)); }

        [Test] public void Sky_DarkensUpToTyphoon_AndClearsAfter() { Assert.Less(StormScience.Darkness(StormStage.LowPressureArea), StormScience.Darkness(StormStage.TropicalDepression)); Assert.Less(StormScience.Darkness(StormStage.TropicalStorm), StormScience.Darkness(StormStage.Typhoon)); Assert.AreEqual(0f, StormScience.Darkness(StormStage.AfterTheStorm)); }
        [Test] public void Typhoon_PushesBackHarderThanWalking_OnlyWhenExposed() { Assert.Greater(StormScience.WindPush(StormStage.Typhoon, true), 5f); Assert.AreEqual(0f, StormScience.WindPush(StormStage.Typhoon, false)); }
        [Test] public void Depression_PushesLightlyEverywhere() => Assert.AreEqual(1.5f, StormScience.WindPush(StormStage.TropicalDepression, false));
        [Test] public void RainOnScreen_FromTropicalStorm() { Assert.AreEqual(0f, StormScience.RainShare(StormStage.TropicalDepression)); Assert.Greater(StormScience.RainShare(StormStage.TropicalStorm), 0f); Assert.AreEqual(1f, StormScience.RainShare(StormStage.Typhoon)); }
    }
}
