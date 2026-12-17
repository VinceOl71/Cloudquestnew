using NUnit.Framework;

namespace CloudQuest.Tests
{
    public class CloudCurriculumTests
    {
        [Test] public void Cirrus_UnlocksIn_1_2() => Assert.AreEqual("1-2", CloudCurriculum.UnlocksIn(CloudType.Cirrus).ToString());

        [Test]
        public void Rain_IsOffInWorld1()
        {
            Assert.IsFalse(CloudCurriculum.RainFallsIn(1));
            Assert.IsTrue(CloudCurriculum.RainFallsIn(2));
        }
    }
}
