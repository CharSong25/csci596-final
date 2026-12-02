/* Project extension by Char Song: dense per-atom export and seed control.
 * Forces, integration, and PBC are reused unchanged from course HW7.
 * The supplied source remains intact in baseline/.
 * Usage: md_export SEED output.bin < md.in
 */
#define main course_baseline_main
#include "baseline/md.c"
#undef main
#include <stdint.h>
#include <stdlib.h>
#include <errno.h>

static void export_frame(FILE *out) {
    double sum = 0.0, props[4], atom[7];
    int i, k;
    for (i=0; i<nAtom; ++i)
        for (k=0; k<3; ++k) sum += rv[i][k]*rv[i][k];
    props[0] = stepCount*DeltaT;
    props[1] = sum/(3.0*nAtom);
    props[2] = potEnergy/nAtom; /* Do not normalize the global accumulator. */
    props[3] = (0.5*sum+potEnergy)/nAtom;
    if (fwrite(props,sizeof(double),4,out)!=4) { perror("write properties"); exit(1); }
    for (i=0; i<nAtom; ++i) {
        atom[6]=0.0;
        for (k=0; k<3; ++k) {
            atom[k]=r[i][k]; atom[k+3]=rv[i][k];
            atom[6]+=0.5*rv[i][k]*rv[i][k];
        }
        if (fwrite(atom,sizeof(double),7,out)!=7) { perror("write atom"); exit(1); }
    }
}

int main(int argc, char **argv) {
    long seed_value;
    char *end;
    FILE *out;
    uint16_t endian=1;
    int i,k;
    double seed, e[3], v_sum[3]={0,0,0};
    if (argc!=3) { fprintf(stderr,"Usage: md_export SEED output.bin < md.in\n"); return 2; }
    errno=0; seed_value=strtol(argv[1],&end,10);
    if (errno || *end || seed_value<1 || seed_value>=2147483647L) { fprintf(stderr,"Invalid seed\n"); return 2; }
    if (*(unsigned char*)&endian!=1 || sizeof(double)!=8) { fprintf(stderr,"Requires little-endian float64\n"); return 2; }
    InitParams();
    if (InitUcell[0]<1 || InitUcell[1]<1 || InitUcell[2]<1 ||
        (double)4*InitUcell[0]*InitUcell[1]*InitUcell[2]>NMAX ||
        !isfinite(Density) || Density<=0 || !isfinite(InitTemp) || InitTemp<0 ||
        !isfinite(DeltaT) || DeltaT<=0 || StepLimit<1) { fprintf(stderr,"Invalid control input\n"); return 2; }
    for (k=0;k<3;++k) if (!isfinite(Region[k]) || Region[k]<=2*RCUT) { fprintf(stderr,"Box must exceed twice cutoff\n"); return 2; }
    InitConf();
    if (seed_value!=13597) {
        seed=(double)seed_value;
        for (i=0;i<nAtom;++i) {
            RandVec3(e,&seed);
            for (k=0;k<3;++k) { rv[i][k]=sqrt(3*InitTemp)*e[k]; v_sum[k]+=rv[i][k]; }
        }
        for (i=0;i<nAtom;++i) for (k=0;k<3;++k) rv[i][k]-=v_sum[k]/nAtom;
    }
    ComputeAccel();
    out=fopen(argv[2],"wb");
    if (!out) { perror("open output"); return 1; }
    fprintf(out,"{\"format\":\"mdts_f64_le_v1\",\"atoms\":%d,\"frames\":%d,\"dt\":%.17g,\"box\":[%.17g,%.17g,%.17g],\"seed\":%ld,\"density\":%.17g,\"initial_temperature\":%.17g,\"units\":\"reduced LJ\",\"atom_order\":\"fixed zero-based row index\"}\n", nAtom,StepLimit+1,DeltaT,Region[0],Region[1],Region[2],seed_value,Density,InitTemp);
    stepCount=0; export_frame(out);
    for (stepCount=1;stepCount<=StepLimit;++stepCount) { SingleStep(); export_frame(out); }
    if (fclose(out)) { perror("close output"); return 1; }
    printf("Exported %d atoms, %d frames, seed %ld\n",nAtom,StepLimit+1,seed_value);
    return 0;
}
