// PPA adapter for meshoptimizer v0.25; no upstream code bundled.
// Text protocol is private between this executable and pocketport.
#include <meshoptimizer.h>
#include <iostream>
#include <iomanip>
#include <cmath>
#include <vector>
int main() {
    size_t nv, ni, target;
    float error;
    if (!(std::cin>>nv>>ni>>target>>error) || nv<3 || nv>4096 || ni<3 || ni>12288 ||
        ni%3 || target<3 || target>ni || target%3 || !std::isfinite(error) || error<0 || error>1) return 2;
    std::vector<float> v(nv*8);
    std::vector<unsigned char> lock(nv);
    for (size_t i=0;i<nv;i++) {
        for (size_t j=0;j<8;j++) if (!(std::cin>>v[i*8+j]) || !std::isfinite(v[i*8+j])) return 2;
        unsigned l; if (!(std::cin>>l) || l>1) return 2;
        lock[i]=l?meshopt_SimplifyVertex_Lock:0;
    }
    std::vector<unsigned int> in(ni),out(ni);
    for (auto& i:in) if (!(std::cin>>i) || i>=nv) return 2;
    const float weights[]={1,1,1,1,1};
    float achieved=0;
    size_t count=meshopt_simplifyWithAttributes(out.data(),in.data(),ni,v.data(),nv,8*sizeof(float),
        v.data()+3,8*sizeof(float),weights,5,lock.data(),target,error,meshopt_SimplifyLockBorder,&achieved);
    if (!count || count>ni || count%3 || !std::isfinite(achieved)) return 3;
    std::cout<<std::setprecision(9)<<achieved<<" "<<count<<"\n";
    for (size_t i=0;i<count;i++) std::cout<<out[i]<<" ";
    std::cout<<"\n";
    return std::cout?0:3;
}
